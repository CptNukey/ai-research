# Alternatieven voor KubeVirt: een werkplek met een GPU-slice voor onderzoekers

**Status:** afgerond
**Laatst bijgewerkt:** 2026-12-08
**Versies:** Zero to JupyterHub 4.4.5, Kueue 0.21.0, PyTorch 2.14.1, NVIDIA GPU Operator v26.7.3, Coder 2.40.0, Kubeflow Notebooks 2.0.0, Onyxia 12.1.1, Eclipse Che 7.125.0

Markering: **G** = gedocumenteerd (documentatie of broncode), **A** = afgeleid (eigen conclusie), **T** = getest op 2026-12-08 in een Linux-omgeving **zonder cluster en zonder GPU**. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Niets in dit onderzoek is op een cluster of GPU getest.**

## Vraag

Welke alternatieven voor KubeVirt zijn er om onderzoekers op een Kubernetes-cluster met een deel van een GPU te laten werken: modellen trainen met PyTorch, neurale netwerken bouwen en modellen toepassen op eigen data? Het moet air-gapped kunnen.

## Antwoord en advies

**Het kan zonder VM's en volledig air-gapped, met JupyterHub als basis.**

| Waarvoor | Oplossing |
|---|---|
| Interactief werken (code, uitproberen, kleine modellen) | JupyterHub, met per profiel een MIG-slice |
| Langere trainingen | Een Kubernetes Job in een namespace per team, met Kueue als wachtrij |
| Software | Eén zelfgebouwd image met PyTorch, voor notebooks én jobs |
| Extra pakketten, modellen, data | Een interne pakketindex en eigen opslag |

**Wat je inlevert ten opzichte van KubeVirt:** een container deelt de kernel met de node. Een VM-grens rond een GPU-slice krijg je met containers niet: Kata Containers geeft alleen hele GPU's door **G** [B22], gVisor ondersteunt geen MIG **G** [B23] en Kubernetes user namespaces worden niet ondersteund voor GPU-pods **G** [B20]. **Is een harde scheiding een eis, dan blijf je bij [KubeVirt met vGPU](../2026-12-kubevirt-gpu/README.md)** of geef je onderzoekers eigen nodes. **A**

Doe dit in deze volgorde:

1. Controleer of een pod bij GPU's kan die niet zijn toegewezen. Zie [afscherming](04-afscherming.md).
2. Bouw het [image](voorbeelden/Dockerfile) en zet de [pakketten en modellen](03-airgapped.md) over.
3. Voeg de [JupyterHub-instellingen](voorbeelden/jupyterhub-values.yaml) toe en probeer het met een paar onderzoekers.
4. Voeg [jobs met een wachtrij](02-trainen-en-gebruiken.md) toe zodra trainingen langer duren dan een werksessie.

## De alternatieven naast elkaar

| Alternatief | Wat de onderzoeker krijgt | GPU-slice | Air-gapped | Oordeel |
|---|---|---|---|---|
| **JupyterHub** | notebooks en terminal in de browser | ja, per profiel (**T**) | ja (**A**) | **Aanbevolen** |
| **Jobs + Kueue** | training die doorloopt zonder browser | ja (**A**) | ja (**A**) | **Aanbevolen**, naast JupyterHub |
| Coder | volledige ontwikkelomgeving: VS Code, SSH | via een template (**A**) | ja (**G** [B3]) | Optie als notebooks te beperkt zijn; auditlog en quota zijn betaald (**G** [B5]) |
| Onyxia | selfservice-catalogus met Jupyter, RStudio, VS Code | met MIG pas na een eigen chart (**A** [B8]) | deels nagegaan | Interessant, meer werk |
| Eclipse Che | IDE-werkruimtes in de browser | via devfile-overrides (**G** [B10]) | ja (**G** [B9]) | Niet: gericht op softwareontwikkeling (**A**) |
| Kubeflow Notebooks | Jupyter, RStudio, VS Code | niet nagegaan | niet nagegaan | Niet nu: versie 2 is bèta en vraagt het hele Kubeflow-platform (**G** [B6]) |

Meer per platform: [werkplekken](01-werkplekken.md).

```mermaid
flowchart LR
    subgraph buiten [Met internet]
        B[Image bouwen, pakketten en modellen ophalen] --> S[Scannen en controleren]
    end
    subgraph binnen [Air-gapped]
        R[(Registry)]
        P[(Pakketindex)]
        D[(Modellen en data)]
        U[Onderzoeker] --> H[JupyterHub]
        H --> N[Notebook op een MIG-slice]
        U -- kubectl --> Q[Kueue-wachtrij]
        Q --> J[Trainingsjob op een MIG-slice]
        R --> N
        R --> J
        P --> N
        D --> N
        D --> J
    end
    S -- overzetten --> R
    S -- overzetten --> P
    S -- overzetten --> D
```

## Scope en aannames

- Zelfde uitgangspunt als de eerdere GPU-onderzoeken: RKE2, Ubuntu, NVIDIA GPU Operator, H200, een bestaande JupyterHub, MIG-strategie `mixed`.
- Voorbeeldindeling van één H200: 2× `1g.18gb` en 1× `2g.35gb` voor notebooks, 1× `3g.71gb` voor jobs. Het opdelen zelf staat in het onderzoek over GPU opsplitsen (map `onderzoek/2026-12-gpu-opsplitsen`, toegevoegd met PR #4).
- Een training past in één slice. Training verdeeld over meerdere GPU's valt buiten dit advies.
- Onderzoekers zijn bekende, ingelogde medewerkers, maar je wilt niet dat ze bij elkaars data of bij andere diensten kunnen.
- Niet onderzocht: modellen als API aanbieden, Slurm op Kubernetes, virtuele clusters.

## Wat je nodig hebt zonder internet

| Onderdeel | Versie | Vindplaats |
|---|---|---|
| Basisimage voor het eigen image | `minimal-notebook:da72cd141e19` (2,5 GB) | `quay.io/jupyter/minimal-notebook` [B17] |
| PyTorch en torchvision met afhankelijkheden | 2.14.1 en 0.29.1, 32 pakketten, 3,05 GB | PyPI; [lijst](03-airgapped.md#2-python-pakketten) (**T**) |
| Zero to JupyterHub (chart) | 4.4.5 | `https://hub.jupyter.org/helm-chart/` of GitHub `jupyterhub/helm-chart` |
| Kueue | `registry.k8s.io/kueue/kueue:v0.21.0` en `manifests.yaml` | GitHub-release `kubernetes-sigs/kueue` v0.21.0 [B13] |

De images van de JupyterHub-chart 4.4.5 (**T**: uit de gepubliceerde chart gelezen). Welke je nodig hebt, hangt af van welke onderdelen aan staan:

```text
quay.io/jupyterhub/k8s-hub:4.4.5
quay.io/jupyterhub/configurable-http-proxy:5.4.0
quay.io/jupyterhub/k8s-secret-sync:4.4.5
quay.io/jupyterhub/k8s-network-tools:4.4.5
quay.io/jupyterhub/k8s-singleuser-sample:4.4.5
quay.io/jupyterhub/k8s-image-awaiter:4.4.5
docker.io/library/traefik:v3.6.12
registry.k8s.io/kube-scheduler:v1.30.14
registry.k8s.io/pause:3.10.1
```

## Wat is wel getest

| Wat | Uitkomst |
|---|---|
| [train.py](voorbeelden/train.py) en [infer.py](voorbeelden/infer.py) op CPU met PyTorch 2.14.1 | Trainen, hervatten vanaf een checkpoint en voorspellen werken |
| Notebook-pods, gegenereerd met de configuratie van chart 4.4.5 en KubeSpawner 7.1.0 | Juiste MIG-resource per profiel; voldoet aan de regels van Pod Security `restricted` |
| Manifests tegen de schema's van Kubernetes 1.35–1.37 en de Kueue-CRD's | Geldig |
| Afhankelijkheden van PyTorch oplossen tegen PyPI (Python 3.13) | 32 pakketten |

Niet getest: het image bouwen, GPU's en MIG, netwerkbeleid, de wachtrij en rechten op een echt cluster.

## Risico's en open punten

- **Gedeelde kernel.** Een lek in kernel of GPU-driver raakt alle gebruikers van de node. **A** Op een cluster met één node delen onderzoekers die node ook met andere diensten.
- **Data kan het platform verlaten via de browser.** Wie data ziet in een notebook, kan die ook downloaden naar de eigen werkplek. Of dat mag, is een beleidsvraag. **A**
- **Slices raken op.** Vier slices in het voorbeeld betekent vier gelijktijdige GPU-gebruikers.
- **Notebooks en jobs delen geen home-map vanzelf.** Een volume claim hoort bij één namespace. **G** [B24] Zie [trainen](02-trainen-en-gebruiken.md#data-en-code-bij-de-job-krijgen).
- Hoeveel GPU-geheugen onderzoekers nodig hebben, is niet bekend. Dat bepaalt de indeling.

## Volgende stappen

1. De GPU-toegangstest uit [afscherming](04-afscherming.md) uitvoeren.
2. Beslissen: is de gedeelde kernel acceptabel voor de data waarmee onderzoekers werken?
3. Een proef met twee onderzoekers: image, JupyterHub-profielen, `train.py` op een slice.
4. Daarna pas Kueue en teamnamespaces.
