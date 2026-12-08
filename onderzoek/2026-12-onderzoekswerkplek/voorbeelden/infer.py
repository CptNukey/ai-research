#!/usr/bin/env python3
"""Pas een met train.py getraind model toe op nieuwe data.

Gebruik:
    python infer.py --model /output/model.pt --data /data/nieuw.csv --out /output/uitkomst.csv

Het invoerbestand heeft dezelfde kolommen als bij het trainen (de labelkolom mag
ontbreken). De uitvoer is de invoer plus de kolommen 'voorspelling' en 'zekerheid'.
"""
import argparse
import csv

import torch

from train import build_model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--batch-size", type=int, default=1024)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    # weights_only=True: laadt alleen gewichten en eenvoudige waarden, voert geen code uit.
    saved = torch.load(args.model, map_location=device, weights_only=True)
    model = build_model(len(saved["features"]), len(saved["classes"]), saved["hidden"]).to(device)
    model.load_state_dict(saved["model"])
    model.eval()

    with open(args.data, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise SystemExit(f"geen regels in {args.data}")
    missing = [name for name in saved["features"] if name not in rows[0]]
    if missing:
        raise SystemExit(f"kolommen ontbreken: {', '.join(missing)}")

    x = torch.tensor([[float(r[name]) for name in saved["features"]] for r in rows])
    x = (x - saved["mean"].cpu()) / saved["std"].cpu()

    results = []
    with torch.inference_mode():
        for batch in x.split(args.batch_size):
            probabilities = model(batch.to(device)).softmax(1).cpu()
            confidence, index = probabilities.max(1)
            results += zip(index.tolist(), confidence.tolist())

    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=[*rows[0], "voorspelling", "zekerheid"])
        writer.writeheader()
        for row, (index, confidence) in zip(rows, results):
            writer.writerow({**row, "voorspelling": saved["classes"][index], "zekerheid": f"{confidence:.3f}"})
    print(f"{len(rows)} regels geschreven naar {args.out}")


if __name__ == "__main__":
    main()
