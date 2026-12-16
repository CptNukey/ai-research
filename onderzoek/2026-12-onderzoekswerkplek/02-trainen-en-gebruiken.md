# 2. Trainen en modellen gebruiken

Markering: **G** = gedocumenteerd, **A** = afgeleid, **T** = getest zonder cluster of GPU. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

## Welke PyTorch-versie

De gewone Linux-pakketten van PyTorch op PyPI bevatten al CUDA. **G** [B15]

| PyTorch | CUDA in het PyPI-pakket | Python | Opmerking |
|---|---|---|---|
| **2.14.1** (gekozen) | 13.0 (**T**) | 3.10 of nieuwer | Past bij driverreeks 580 |
| 2.15.0 | 13.2 | 3.11 of nieuwer | Nieuwer dan driverreeks 580 |

- CUDA 13.x vraagt minimaal driver 580. Binnen CUDA 13 draait software van een nieuwere toolkit ook op een 580-driver, met mogelijk niet alle functies. **G** [B16]
- Advies bij driver 580: 2.14.1. **A**
- Is de driver ouder dan 580, gebruik dan een CUDA 12.6-build van 2.14; die staat niet op PyPI maar op de PyTorch-index. **G** [B14]

Controleren in een notebook:

```python
import torch
print(torch.__version__, torch.version.cuda, torch.cuda.is_available())
print(torch.cuda.get_device_properties(0).total_memory / 2**30, "GiB")  # grootte van de slice
```

## Werken met een slice

- Voor PyTorch is een slice een gewone GPU: `device = "cuda"`. **A**
- Het geheugen is dat van de slice. Bij `CUDA out of memory`: kleinere batch, mixed precision (`torch.autocast`), of een groter profiel. **A**
- Training verdelen over meerdere slices: niet op rekenen. NCCL ondersteunt MIG pas vanaf 2.31 en dan experimenteel. **G** [B25]
- `DataLoader` met meerdere processen gebruikt gedeeld geheugen; de standaardgrootte in een container is te klein. **G** [B14] Koppel daarom een geheugenvolume op `/dev/shm`. Dat telt mee voor de geheugenlimiet van de pod. **A**

## Interactief of als Job

| | Notebook | Job |
|---|---|---|
| Loopt door als de browser dicht is | tot de server wordt opgeruimd | ja |
| Slice komt vrij | pas bij stoppen of opruimen | direct na afloop |
| Herstart na een fout | handmatig | automatisch (`backoffLimit`) |
| Geschikt voor | uitproberen | trainingen van uren |

Regel: **uitproberen in een notebook, echt trainen als Job.** **A**

**Let op (2026-12-16):** dit veronderstelt dat onderzoekers Jobs kunnen indienen. De eigenaar meldt dat `kubectl` voor de meeste onderzoekers te complex is. Voor deze opzet blijft langlopend werk daarom voorlopig in het notebook, op een eigen profiel; zie het [onderzoek naar Kueue](../2026-12-kueue/02-geschikt-voor-onze-setup.md#23-per-soort-werk) voor de routes.

## Een trainingsjob met wachtrij

Kueue houdt een Job vast totdat er quota vrij is. Het beheert onder meer gewone Kubernetes Jobs. **G** [B13] Zonder wachtrij blijven pods wachten zonder volgorde of eerlijke verdeling. **A**

```mermaid
flowchart LR
    A[kubectl create job] --> B{Quota vrij?}
    B -- nee --> W[Wacht in de rij] --> B
    B -- ja --> C[Pod start op 3g.71gb] --> D[Checkpoint en model op volume] --> E[Slice vrij]
```

Bestanden (allemaal **niet op een cluster getest**):

1. [team-namespace.yaml](voorbeelden/team-namespace.yaml): namespace, quota, netwerkbeleid en rechten.
2. [kueue.yaml](voorbeelden/kueue.yaml): wachtrij.
3. [trainingsjob.yaml](voorbeelden/trainingsjob.yaml): de training zelf, met de commando's bovenin.

Twee aandachtspunten:

- Kueue beheert in deze opzet alleen Jobs met het label `kueue.x-k8s.io/queue-name`. Een Job zonder label gaat buiten de rij om; de quota van de namespace begrenst die nog wel. **A**
- De wachtrij weet niets van notebooks. Geef jobs en notebooks daarom verschillende MIG-profielen. **A**

Meer over Kueue (werking, installatie, wanneer het zin heeft) staat in het [onderzoek naar Kueue](../2026-12-kueue/README.md). Dat is gelezen voor v0.21.1; dit hoofdstuk voor v0.21.0.

**Kubeflow Trainer 2.4.0 en KubeRay 1.8.0 zijn nu niet nodig.** Ze zijn bedoeld voor verdeelde training en Ray-clusters. **G** [B11, B12] Met één slice per training voegt dat niets toe. **A**

## Data en code bij de Job krijgen

Een volume claim hoort bij één namespace. **G** [B24] De Job in de teamnamespace ziet de home-map van de notebook dus niet. Kies:

| Manier | Wanneer |
|---|---|
| Code als ConfigMap, data op een volume in de teamnamespace (zoals in het voorbeeld) | Om te beginnen |
| Code uit een interne Git-server | Zodra er meer dan een paar scripts zijn |
| Gedeelde opslag (NFS) of S3-opslag voor data en resultaten | Als notebook en Job bij dezelfde bestanden moeten |

De onderzoeker heeft voor deze route `kubectl` met eigen aanmelding nodig vanaf een werkplek die de API-server mag bereiken. **A** Kan dat niet, dan blijft trainen in een notebook over, met een ruimere `cull.maxAge`. De eigenaar meldt (2026-12-15) dat `kubectl` voor de meeste onderzoekers te complex is; voor hen is dat dus de route.

## Een neuraal netwerk trainen en toepassen

[train.py](voorbeelden/train.py) traint een klein netwerk op een CSV-bestand en bewaart na elke epoch een checkpoint. [infer.py](voorbeelden/infer.py) past het model toe op nieuwe data. Beide zijn **T** (CPU, PyTorch 2.14.1).

```bash
python train.py --data /data/train.csv --label klasse --out /resultaten/run-1
python infer.py --model /resultaten/run-1/model.pt --data /data/nieuw.csv --out /resultaten/uitkomst.csv
```

Het is een startpunt, geen sjabloon voor elk soort data. Voor beelden of tekst verandert het inlezen en het netwerk, niet de manier van draaien. **A**

**Bestaande modellen gebruiken:** zet ze op een alleen-lezen volume (`/models`) en laad ze vanaf een pad. **A** Zie [modellen](03-airgapped.md#3-modellen). Past een groot taalmodel niet in een slice, dan helpt een kleinere (gekwantiseerde) variant of een gedeelde modeldienst. **A**

## Resultaten bijhouden (optioneel)

MLflow 3.18.0 kan zelf worden gehost voor experimenten en modellen. Zet `MLFLOW_DISABLE_TELEMETRY=true`, en zet aanmelden aan (`basic-auth`), dat is een aparte optie. **G** [B19] Begin zonder; voeg het toe als onderzoekers runs willen vergelijken. **A**
