# Een GPU opdelen voor onderzoekers op Kubernetes

**Status:** afgerond
**Laatst bijgewerkt:** 2026-12-14
**Versies:** NVIDIA GPU Operator v26.7.3 (device plugin v0.20.2, MIG Manager v0.15.2), DRA driver v0.5.1, Kubernetes 1.34 t/m 1.37, GPU: H200

Markering: **G** = gedocumenteerd (documentatie of broncode), **A** = afgeleid (eigen conclusie). `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Niets in dit onderzoek is op een cluster of GPU getest.** Alle commando's en manifests zijn **niet getest**.

## Vraag

Hoe deel je een GPU op in kleinere stukken (MIG, vGPU, DRA en andere), hoe werkt dat op een Kubernetes-cluster, en hoe geef je onderzoekers een klein stuk?

## Antwoord en advies

**Geef onderzoekers MIG-slices, ingesteld via de GPU Operator.** Een H200 is op te delen in maximaal 7 stukken met elk eigen geheugen en eigen rekeneenheden. **G** [B1] Onderzoekers vragen zo'n stuk aan in hun pod, net als een hele GPU.

Advies in volgorde:

1. **Controleer eerst of een pod bij GPU's kan die niet zijn toegewezen.** Volgens een securitybulletin van NVIDIA (januari 2025) kan dat bij een standaardinstallatie mogelijk zijn. **G** [B12] Zie [toegang dichtzetten](04-beheer.md#1-toegang-tot-gpus-dichtzetten).
2. Zet de MIG-strategie op `mixed` en kies een vaste indeling: een paar hele GPU's voor groot werk, de rest in slices. Zie [MIG](01-mig.md).
3. Begrens per namespace met een quota en laat JupyterHub stilstaande servers opruimen. Zie [beheer](04-beheer.md).
4. Gebruik time-slicing alleen voor licht werk, waarbij het niet erg is dat gebruikers elkaars geheugen kunnen vullen of elkaar kunnen laten crashen. Zie [andere methodes](02-andere-methodes.md).
5. **Stap nog niet over op DRA.** Op een bestaand cluster is er geen ondersteunde overstap en de interessante functies zijn alpha. Zie [DRA](03-dra.md).
6. vGPU is voor VM's. Voor een VM met een deel van een GPU is vGPU op MIG-slices (MIG-backed vGPU) de route, ook in NVIDIA's documentatie van release 8.4 en 9.1. Zie het [KubeVirt-onderzoek](../2026-12-kubevirt-gpu/05-gpu-delen-mig-vgpu.md) en [vGPU met MIG combineren](../2026-12-kubevirt-gpu/06-vgpu-met-mig-combineren.md). Met DRA kan een VM geen MIG-slice krijgen, zie [DRA met KubeVirt](../2026-12-kubevirt-gpu/07-dra-met-kubevirt.md).

Voor de onderzoekers zelf is er een [korte handleiding](05-handleiding-onderzoekers.md).

## De methodes naast elkaar

| Methode | Stukken per GPU | Eigen geheugen | Fouten van een ander blijven weg | Bedoeld voor | Oordeel |
|---|---|---|---|---|---|
| **MIG** | tot 7 (**G** [B1]) | ja, in hardware | ja (**G** [B6, B14]) | containers | **Aanbevolen** |
| Time-slicing | zelf te kiezen | nee (**G** [B6, B10]) | nee (**G** [B6, B10]) | containers | Alleen licht werk |
| MPS | zelf te kiezen | begrensd per gebruiker (**G** [B10]) | niet gegarandeerd (**A**) | containers | Niet: experimenteel (**G** [B10]) |
| vGPU | tot 7 met MIG | ja | ja, met MIG | VM's | Alleen voor VM's, licentie nodig |
| HAMi, KAI Scheduler | fijner dan MIG | begrensd in software, of niet | nee (**A**) | containers | Niet nu |

**DRA staat niet in de tabel.** Het is geen manier van delen, maar een nieuwere manier van aanvragen en toewijzen. Het kan MIG, time-slicing en MPS aansturen. **G** [B14]

```mermaid
flowchart TD
    A[Iemand heeft een deel van een GPU nodig] --> V{In een VM?}
    V -- ja --> VG[vGPU: zie KubeVirt-onderzoek]
    V -- nee --> I{Moeten gebruikers van elkaar gescheiden zijn?}
    I -- ja --> M[MIG]
    I -- nee --> N{Meer dan 7 gebruikers per GPU en licht werk?}
    N -- nee --> M
    N -- ja --> T[Time-slicing, eventueel bovenop MIG]
```

## Hoe het op het cluster werkt

```mermaid
flowchart LR
    B[Beheerder zet node-label mig.config] --> MM[MIG Manager maakt de slices]
    MM --> DP[Device plugin meldt ze aan Kubernetes]
    P[Pod vraagt nvidia.com/mig-1g.18gb] --> S[Scheduler zoekt een vrije slice]
    DP --> S
    S --> C[Container ziet alleen die slice]
```

- De GPU Operator installeert driver, container toolkit, device plugin, MIG Manager en monitoring.
- De **MIG Manager** leest een label op de node en maakt de bijbehorende slices. Hij past dat ook weer toe als hij opnieuw start, bijvoorbeeld na een reboot. **G** [B9]
- De **device plugin** meldt elke slice als resource. Kubernetes telt alleen aantallen; welke slice een pod krijgt kies je niet. **A**
- Een onderzoeker hoeft niets over de hardware te weten, alleen de resourcenaam.

## Welke maat

| Resource | Geheugen (in de naam) | Deel van de rekenkracht | Per H200 (**G** [B1]) |
|---|---|---|---|
| `nvidia.com/mig-1g.18gb` | 18 GB | 1/7 | 7 |
| `nvidia.com/mig-1g.35gb` | 35 GB | 1/7 | 4 |
| `nvidia.com/mig-2g.35gb` | 35 GB | 2/7 | 3 |
| `nvidia.com/mig-3g.71gb` | 71 GB | 3/7 | 2 |
| `nvidia.com/mig-4g.71gb` | 71 GB | 4/7 | 1 |
| `nvidia.com/mig-7g.141gb` | 141 GB | 7/7 | 1 |

Het bruikbare geheugen (in GiB) is iets lager dan het getal in de naam. **A** [B14]

**Voorstel om mee te beginnen (A):** één GPU in de indeling `all-balanced` (2× 1g.18gb, 1× 2g.35gb, 1× 3g.71gb, **G** [B8]). Dat geeft klein, middel en groot. Meet een paar weken wat gebruikt wordt en pas dan aan. Hoeveel geheugen jullie onderzoekers echt nodig hebben, is niet bekend.

## Scope en aannames

- GPU's: H200. Andere types hebben andere profielen.
- Kubernetes met RKE2 en Ubuntu, GPU Operator met `ClusterPolicy` (de device plugin), CDI aan (standaard in v26.7.3, **G** [B8]).
- Onderzoekers werken in JupyterHub of met eigen pods en jobs, en draaien eigen code en eigen images.
- Air-gapped: alles komt uit een interne registry.
- Draai je een oudere GPU Operator, controleer dan de verschillen. Automatisch gegenereerde MIG-configuraties bestaan sinds v26.3.0 (**G** [B5]) en DRA via de Operator sinds v26.7.0 (**G** [B7]).

## Wat je nodig hebt zonder internet

MIG, time-slicing en quota vragen niets extra's als de GPU Operator al draait. **A**

| Onderdeel | Versie | Vindplaats |
|---|---|---|
| Helm chart `gpu-operator` | v26.7.3 | `https://helm.ngc.nvidia.com/nvidia` |
| `k8s-device-plugin` (ook GFD) | v0.20.2 | `nvcr.io/nvidia/k8s-device-plugin` |
| `k8s-mig-manager` | v0.15.2 | `nvcr.io/nvidia/cloud-native/k8s-mig-manager` |
| `container-toolkit` | v1.20.2 | `nvcr.io/nvidia/k8s/container-toolkit` |
| `dcgm-exporter` | 4.7.0-4.9.0-distroless | `nvcr.io/nvidia/k8s/dcgm-exporter` |
| Testimage | `vectoradd-cuda12.5.0` | `nvcr.io/nvidia/k8s/cuda-sample` |
| Alleen voor DRA: `dra-driver-nvidia-gpu` | v0.5.1 | `nvcr.io/nvidia/dra-driver-nvidia-gpu` |
| Image voor onderzoekers | zelf te bouwen | Python met een CUDA-versie van PyTorch o.i.d. |

De versies komen uit de `values.yaml` van v26.7.3 (**G** [B8]); het testimage uit de demo's van de DRA driver (**G** [B14]). De driverimages en overige onderdelen van de Operator staan niet in deze lijst.

## Risico's en open punten

- **Niets is getest.** Begin met één GPU en een testnamespace.
- Een andere indeling toepassen kan alleen als er geen werk op die GPU's draait. **G** [B5] Plan dat in.
- Overschakelen van strategie `single` naar `mixed` verandert resourcenamen. Bestaande workloads moeten mee. Zie [MIG](01-mig.md#2-strategie-single-of-mixed).
- De toegang buiten Kubernetes om is afgeleid uit documentatie en broncode, niet nagespeeld. Doe de test.
- De DRA driver noemt GPU-toewijzing in zijn README "nog niet officieel ondersteund", terwijl de GPU Operator het sinds v26.7.0 aanbiedt. **G** [B14, B7] Dat spreekt elkaar tegen.
- De bronnen spreken elkaar ook tegen over time-slicing op een MIG-slice via DRA. Zie [DRA](03-dra.md#tegenstrijdigheden).
- Open: hoeveel geheugen onderzoekers nodig hebben, en of het aantal slices genoeg is voor het aantal gebruikers.
- Een wachtrij met Kueue als alle slices bezet zijn: zie het [onderzoek naar Kueue](../2026-12-kueue/README.md).

## Volgende stappen

1. Doe de [toegangstest](04-beheer.md#1-toegang-tot-gpus-dichtzetten).
2. Noteer de huidige MIG-strategie en welke workloads welke GPU-resource vragen.
3. Richt één GPU in met slices en een testnamespace met quota.
4. Laat een paar onderzoekers de [handleiding](05-handleiding-onderzoekers.md) volgen en meet het gebruik.

## Wijzigingen

| Datum | Wat |
|---|---|
| 2026-12-08 | Eerste versie. |
| 2026-12-14 | Verwijzingen naar het KubeVirt-onderzoek aangevuld (vGPU op MIG-slices in release 8.4 en 9.1, hoofdstuk 6 en 7) en een korte samenvatting in [andere methodes](02-andere-methodes.md#3-vgpu). De conclusies zijn niet veranderd. |
| 2026-12-15 | Verwijzingen naar het [Kueue-onderzoek](../2026-12-kueue/README.md) toegevoegd in dit overzicht en in [beheer](04-beheer.md). Geen conclusie gewijzigd. |
