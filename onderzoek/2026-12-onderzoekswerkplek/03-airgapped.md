# 3. Air-gapped: alles binnenkrijgen

Markering: **G** = gedocumenteerd, **A** = afgeleid, **T** = getest zonder cluster of GPU. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**De commando's in dit hoofdstuk zijn niet getest, tenzij er T bij staat.**

## Wat er binnen moet komen

| Soort | Hoe vaak | Waar het landt |
|---|---|---|
| Container-images | bij updates | intern registry |
| Python-pakketten | doorlopend, op verzoek | interne pakketindex |
| Modellen | op verzoek | alleen-lezen volume of objectopslag |
| Datasets van buiten | op verzoek | volume of objectopslag |
| Editor-uitbreidingen | zelden | in het image |

## 1. Images

Bouw het [Dockerfile](voorbeelden/Dockerfile) buiten, want de stappen halen software van conda-forge en PyPI. Daarna scannen, overzetten en in het interne registry zetten:

```bash
# buiten
docker build -t registry.example.internal/onderzoek/pytorch-notebook:2.14.1-1 .
docker save registry.example.internal/onderzoek/pytorch-notebook:2.14.1-1 -o pytorch-notebook.tar
# binnen
docker load -i pytorch-notebook.tar
docker push registry.example.internal/onderzoek/pytorch-notebook:2.14.1-1
```

- Zet PyTorch **in** het image. Dan hoeft niemand bij het starten gigabytes te installeren. **A**
- Geef elke build een nieuwe tag en overschrijf geen bestaande: dan is een training later te herhalen. **A**

## 2. Python-pakketten

Onderzoekers zullen om extra bibliotheken vragen. Zet daarvoor een interne pakketindex neer (een repositorybeheerder met PyPI-ondersteuning, of devpi) en wijs `PIP_INDEX_URL` ernaartoe. **A** Controleer bij een repositorybeheerder de grenzen van de gratis editie.

PyTorch 2.14.1 en torchvision 0.29.1 bestaan samen uit **32 pakketten, 3,05 GB** (**T**: opgelost tegen PyPI op 2026-12-08, Linux x86_64, Python 3.13; dezelfde versies bij Python 3.14):

```text
torch==2.14.1
torchvision==0.29.1
cuda-toolkit==13.0.3.0
cuda-bindings==13.5.1
cuda-pathfinder==1.9.1
nvidia-cuda-runtime==13.0.96
nvidia-cuda-nvrtc==13.0.88
nvidia-cuda-cupti==13.0.85
nvidia-nvtx==13.0.85
nvidia-nvjitlink==13.5.79
nvidia-cublas==13.1.1.3
nvidia-cufft==12.0.0.61
nvidia-cufile==1.15.1.6
nvidia-curand==10.4.0.35
nvidia-cusolver==12.0.4.66
nvidia-cusparse==12.6.3.3
nvidia-cusparselt-cu13==0.8.1
nvidia-cudnn-cu13==9.24.0.43
nvidia-nccl-cu13==2.30.7
nvidia-nvshmem-cu13==3.4.5
triton==3.8.0
numpy==2.5.5
pillow==13.0.0
sympy==1.14.0
mpmath==1.3.0
networkx==3.7
Jinja2==3.1.6
MarkupSafe==3.0.4
filelock==4.3.3
fsspec==2026.9.0
setuptools==84.2.1
typing_extensions==4.16.0
```

Zo haal je ze op, op een machine met internet met dezelfde Python-versie en hetzelfde platform:

```bash
pip download --only-binary=:all: -d wheels torch==2.14.1 torchvision==0.29.1
```

Staat PyTorch al in het image, dan gaat het bij de index vooral om **extra** pakketten. Zet torch er toch ook in: een nieuwe virtuele omgeving, of een pakket dat een andere versie eist, haalt het opnieuw op. **A**

> Een pakket installeren is code uitvoeren. Haal pakketten via een gecontroleerde weg binnen, met vaste versies, en niet rechtstreeks op aanvraag.

## 3. Modellen

1. Download buiten, leg versie en controlegetal vast, scan en zet over.
2. Zet ze op een alleen-lezen volume, bijvoorbeeld `/models/<naam>/<versie>`.
3. Laad vanaf het pad en zet `HF_HUB_OFFLINE=1`: dan doet de Hugging Face-bibliotheek geen HTTP-verzoeken. **G** [B18] Zet ook `HF_HUB_DISABLE_TELEMETRY=1`. **G** [B18]

```python
from transformers import AutoModel, AutoTokenizer   # transformers moet apart geïnstalleerd zijn
tokenizer = AutoTokenizer.from_pretrained("/models/<naam>/<versie>")
model = AutoModel.from_pretrained("/models/<naam>/<versie>")
```

> **Kies `safetensors`.** Oudere modelbestanden (`.bin`, `.pt`, `.pkl`) gebruiken pickle en kunnen bij het laden code uitvoeren. Laad eigen bestanden met `torch.load(..., weights_only=True)`. **A**

## 4. Data

- Mount brondata alleen-lezen; schrijf resultaten naar een apart volume. **A**
- Leg per dataset vast wie erbij mag en regel dat met namespaces of opslagrechten, niet met afspraken. **A**

## 5. Wat anders naar buiten wil

| Onderdeel | Instelling |
|---|---|
| Hugging Face | `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1` |
| MLflow | `MLFLOW_DISABLE_TELEMETRY=true` |
| JupyterHub-notebooks | netwerkbeleid zonder publieke adressen, zie [voorbeeld](voorbeelden/jupyterhub-values.yaml) |
| Coder (als je dat kiest) | telemetrie, updatecontrole en STUN uit [B3] |
| VS Code-uitbreidingen | in het image zetten; de openbare marktplaats is onbereikbaar |

## 6. Aanvraagproces

Zonder afspraak wordt elke ontbrekende bibliotheek een los verzoek. Een werkbare opzet **A**:

1. Onderzoeker meldt pakket of model met versie en doel.
2. Eens per week: ophalen, scannen, overzetten.
3. Veelgevraagde pakketten gaan in de volgende versie van het image.
