#!/usr/bin/env python3
"""Train een klein neuraal netwerk op een eigen CSV-bestand (classificatie).

Gebruik:
    python train.py --data /data/train.csv --label klasse --out /output
    python train.py --demo --out /tmp/demo          # zonder eigen data

Alle kolommen behalve --label moeten getallen zijn. Na elke epoch wordt een
checkpoint weggeschreven; draait het script opnieuw met dezelfde --out, dan gaat
het verder waar het was.
"""
import argparse
import csv
import os
import random
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


def read_csv(path, label):
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise SystemExit(f"geen regels in {path}")
    if label not in rows[0]:
        raise SystemExit(f"kolom '{label}' staat niet in {path}")
    features = [name for name in rows[0] if name != label]
    x = torch.tensor([[float(r[name]) for name in features] for r in rows])
    classes = sorted({r[label] for r in rows})
    y = torch.tensor([classes.index(r[label]) for r in rows])
    return x, y, features, classes


def demo_data(n=2000):
    x = torch.randn(n, 4)
    y = ((x[:, 0] + x[:, 1] * x[:, 2]) > 0).long()
    return x, y, ["a", "b", "c", "d"], ["nee", "ja"]


def build_model(n_features, n_classes, hidden):
    return nn.Sequential(
        nn.Linear(n_features, hidden), nn.ReLU(),
        nn.Linear(hidden, hidden), nn.ReLU(),
        nn.Linear(hidden, n_classes),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--data", help="CSV-bestand met trainingsdata")
    source.add_argument("--demo", action="store_true", help="gebruik verzonnen data")
    parser.add_argument("--label", default="label", help="kolom die voorspeld wordt")
    parser.add_argument("--out", required=True, help="map voor model en checkpoint")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--hidden", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--workers", type=int, default=2, help="DataLoader-processen (gebruikt /dev/shm)")
    args = parser.parse_args()

    random.seed(0)
    torch.manual_seed(0)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cuda":
        props = torch.cuda.get_device_properties(0)
        # Bij MIG is dit het geheugen van de slice, niet van de hele GPU.
        print(f"GPU: {props.name}, {props.total_memory / 2**30:.0f} GiB")
    else:
        print("geen GPU gevonden, training draait op de CPU")

    x, y, features, classes = demo_data() if args.demo else read_csv(args.data, args.label)

    order = torch.randperm(len(x))
    cut = max(1, int(len(x) * 0.8))
    train_idx, val_idx = order[:cut], order[cut:]
    mean = x[train_idx].mean(0)
    std = x[train_idx].std(0).clamp_min(1e-6)
    x = (x - mean) / std

    loader = DataLoader(TensorDataset(x[train_idx], y[train_idx]), batch_size=args.batch_size,
                        shuffle=True, num_workers=args.workers, pin_memory=device.type == "cuda")
    model = build_model(len(features), len(classes), args.hidden).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    loss_fn = nn.CrossEntropyLoss()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    checkpoint = out / "checkpoint.pt"
    start = 0
    if checkpoint.exists():
        state = torch.load(checkpoint, map_location=device, weights_only=True)
        model.load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
        start = state["epoch"] + 1
        print(f"verder vanaf epoch {start}")

    for epoch in range(start, args.epochs):
        model.train()
        total = 0.0
        for batch_x, batch_y in loader:
            batch_x, batch_y = batch_x.to(device), batch_y.to(device)
            optimizer.zero_grad()
            loss = loss_fn(model(batch_x), batch_y)
            loss.backward()
            optimizer.step()
            total += loss.item() * len(batch_x)

        model.eval()
        accuracy = float("nan")
        if len(val_idx):
            with torch.inference_mode():
                predicted = model(x[val_idx].to(device)).argmax(1).cpu()
            accuracy = (predicted == y[val_idx]).float().mean().item()
        print(f"epoch {epoch}: loss {total / len(train_idx):.4f}, validatie {accuracy:.3f}", flush=True)

        # Eerst naar een tijdelijk bestand, zodat een afgebroken job geen half checkpoint achterlaat.
        tmp = checkpoint.with_suffix(".tmp")
        torch.save({"model": model.state_dict(), "optimizer": optimizer.state_dict(), "epoch": epoch}, tmp)
        os.replace(tmp, checkpoint)

    torch.save({"model": model.state_dict(), "features": features, "classes": classes,
                "mean": mean, "std": std, "hidden": args.hidden}, out / "model.pt")
    print(f"model opgeslagen in {out / 'model.pt'}")


if __name__ == "__main__":
    main()
