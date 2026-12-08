# KubeVirt met NVIDIA H200: dichtgezette GPU-VM's voor onderzoekers

**Status:** afgerond (bureauonderzoek, niet getest op hardware)
**Laatst bijgewerkt:** 2026-12-08
**Versies:** KubeVirt v1.10.0 · CDI v1.67.0 · NVIDIA GPU Operator v26.7.3 · NVIDIA DRA driver v0.5.1 · Kubernetes 1.35–1.37

## Vraag

Kan KubeVirt H200-GPU's aan VM's geven, zodat onderzoekers een dichtgezette GPU-VM krijgen in plaats van JupyterHub? Hoe werkt dat, wat zijn de beperkingen en hoe hard je het?

## Antwoord en advies

**Ja, met PCI passthrough: een VM krijgt dan een of meer hele GPU's.** Of het past, hangt af van drie dingen:

1. **NVLink.** GPU's die via NVLink verbonden zijn, moeten samen naar dezelfde VM.
2. **Eén modus per node.** Met de GPU Operator is een node óf voor GPU-containers óf voor GPU-VM's. Een inference-dienst in containers (zoals vLLM) kan dan niet op dezelfde node GPU's gebruiken.
3. **Capaciteit.** Zonder vGPU zijn er geen MIG-slices in VM's. Er kunnen dus hooguit zoveel onderzoekers tegelijk een GPU hebben als er GPU's (of NVLink-groepen) zijn.

Voorbeeld voor een server met 4 GPU's:

| Situatie | Maximaal gelijktijdig |
|---|---|
| Passthrough, geen NVLink-brug | 4 VM's met elk 1 GPU |
| Passthrough, twee 2-way bruggen | 2 VM's met elk 2 GPU's |
| Passthrough, één 4-way brug | 1 VM met 4 GPU's |
| Containers met MIG (zonder VM) | tot 28 slices (7 per GPU) |

**Advies**

- **Vervang JupyterHub nog niet.** Controleer eerst de punten hieronder. Dat kost weinig tijd en kan het plan veranderen.
- **Doe een proef op een node die helemaal naar VM-modus kan**, niet op een node met productie-inference.
- **Gebruik de gewone passthrough-route** (GPU Operator met sandbox workloads). De DRA-route kan containers en VM's mengen op één node, maar is Alpha.
- **Geef onderzoekers geen standaard KubeVirt-rechten.** Wie de Kubernetes-rol `edit` heeft, krijgt standaard ook console, VNC, port-forward, schijfexport en het aanmaken van VM's. Zie [03-hardening.md](03-hardening.md).
- **Heb je veel onderzoekers met kleine GPU-behoefte,** dan past een geharde JupyterHub met MIG waarschijnlijk beter. Zie [04-migratie-jupyterhub.md](04-migratie-jupyterhub.md).

## Eerst controleren

Deze commando's lezen alleen. **Niet getest** op jullie omgeving.

```bash
# OS, kernel, Kubernetes en container runtime
kubectl get nodes -o custom-columns=NODE:.metadata.name,OS:.status.nodeInfo.osImage,KERNEL:.status.nodeInfo.kernelVersion,K8S:.status.nodeInfo.kubeletVersion,CRI:.status.nodeInfo.containerRuntimeVersion

# NVLink-topologie (vanuit de driver-pod van de GPU Operator)
kubectl get pods -n gpu-operator -o name | grep nvidia-driver
kubectl exec -n gpu-operator <driver-pod> -- nvidia-smi topo -m
kubectl exec -n gpu-operator <driver-pod> -- nvidia-smi nvlink --status
```

In `topo -m` betekent `NV<n>` tussen twee GPU's dat ze via NVLink verbonden zijn. `PIX`, `PXB`, `PHB`, `NODE` en `SYS` zijn verbindingen via PCIe.

```bash
# Op de node zelf
lspci -nn -d 10de:                      # PCI device ID van de GPU
cat /proc/cmdline                       # intel_iommu=on of amd_iommu=on
ls /sys/kernel/iommu_groups | wc -l     # groter dan 0 als IOMMU actief is
ls -l /dev/kvm                          # virtualisatie beschikbaar
```

En organisatorisch: hoeveel onderzoekers hebben tegelijk een GPU nodig, en hoeveel per persoon?

```mermaid
flowchart TD
    A[GPU-VM's voor onderzoekers] --> B{GPU's via NVLink-brug verbonden?}
    B -- ja --> C[Hele groep naar 1 VM, of bruggen verwijderen]
    B -- nee --> D{Mag de node volledig naar VM-modus?}
    C --> D
    D -- nee --> E[Aparte node, of wachten op volwassen DRA]
    D -- ja --> F{Genoeg GPU's voor het aantal gelijktijdige gebruikers?}
    F -- nee --> G[JupyterHub met MIG houden voor kleine workloads]
    F -- ja --> H[Proef met KubeVirt passthrough]
```

## Scope en aannames

- On-premises, air-gapped Kubernetes (RKE2) op Ubuntu, met Cilium als CNI en de NVIDIA GPU Operator (`ClusterPolicy`).
- NVIDIA H200. Onbekend of het PCIe-kaarten (H200 NVL) of een HGX-bord is, en welke Ubuntu-versie draait.
- Doel: afgeschermde GPU-VM's voor onderzoekers als vervanging van JupyterHub.
- Niets is uitgevoerd op een cluster of op GPU-hardware. Wat wel is gecontroleerd staat onder [Voorbeelden](#voorbeelden).

## Bevindingen

Markering: **G** = gedocumenteerd, **A** = afgeleid (eigen conclusie). `[Bn]` verwijst naar [bronnen.md](bronnen.md).

| # | Bevinding | | Bron |
|---|---|---|---|
| 1 | KubeVirt v1.10.0 (18-11-2026) is gebouwd voor Kubernetes 1.37 en ondersteunt ook 1.36 en 1.35 | G | B1, B5 |
| 2 | NVIDIA ondersteunt passthrough met KubeVirt op Ubuntu 22.04, 24.04 en 26.04 | G | B12 |
| 3 | NVIDIA ondersteunt vGPU met KubeVirt alleen op kernels ouder dan 6.0 (Ubuntu 22.04) | G | B12 |
| 4 | Een node draait één GPU-workloadtype: container, vm-passthrough of vm-vgpu | G | B11 |
| 5 | Bij passthrough moeten direct via NVLink verbonden GPU's naar dezelfde VM | G | B15, B16 |
| 6 | DRA-passthrough in de NVIDIA-driver is Alpha | G | B19 |
| 7 | KubeVirt v1.10.0 houdt een gewone pod niet tegen die een GPU-resource van de device plugin aanvraagt | A | B2, B6 |
| 8 | Op een passthrough-node draait geen DCGM exporter van de operator; GPU-metrics komen uit de VM | G | B14, B15 |
| 9 | VM's met een passthrough-device kunnen niet live migreren | G | B6 |

## Hoofdstukken

| Bestand | Inhoud |
|---|---|
| [01-gpu-opties.md](01-gpu-opties.md) | Passthrough, vGPU, DRA, MIG en NVLink |
| [02-installatie-airgapped.md](02-installatie-airgapped.md) | Architectuur, images, installatiestappen, terugdraaien |
| [03-hardening.md](03-hardening.md) | Rechten, netwerk, VM-instellingen, GPU-risico's, CVE's |
| [04-migratie-jupyterhub.md](04-migratie-jupyterhub.md) | Wat je verliest en wint, alternatieven, proefplan |

## Voorbeelden

| Bestand | Controle |
|---|---|
| [kubevirt-cr.yaml](voorbeelden/kubevirt-cr.yaml) | Tegen het CRD-schema van v1.10.0 |
| [vm-gpu.yaml](voorbeelden/vm-gpu.yaml) | Tegen het CRD-schema van v1.10.0 |
| [rbac-onderzoeker.yaml](voorbeelden/rbac-onderzoeker.yaml) | Tegen het Kubernetes 1.35-schema |
| [networkpolicy.yaml](voorbeelden/networkpolicy.yaml) | Tegen het Kubernetes 1.35-schema |
| [blokkeer-gpu-in-pods.yaml](voorbeelden/blokkeer-gpu-in-pods.yaml) | Schema, plus de CEL-logica in 7 gevallen met `cel-python` |
| [images.txt](voorbeelden/images.txt) | Images om te spiegelen |

Een schemacontrole vindt typefouten in veldnamen. Ze zegt niet dat het op een cluster werkt. `cel-python` is bovendien niet de CEL-implementatie van Kubernetes zelf.

## Wat je nodig hebt zonder internet

| Onderdeel | Versie | Vindplaats |
|---|---|---|
| KubeVirt-images | v1.10.0 | `quay.io/kubevirt/` |
| CDI-images (schijven importeren en klonen) | v1.67.0 | `quay.io/kubevirt/` |
| GPU Operator VM-componenten | zie `images.txt` | `nvcr.io/nvidia/` |
| `kubevirt-operator.yaml`, `kubevirt-cr.yaml`, `virtctl` | v1.10.0 | GitHub-release van `kubevirt/kubevirt` |
| `cdi-operator.yaml`, `cdi-cr.yaml` | v1.67.0 | GitHub-release van `kubevirt/containerized-data-importer` |
| Ubuntu cloud image, NVIDIA-driver voor de VM, pakketten | zelf te kiezen | Eigen mirror |

De volledige lijst staat in [02-installatie-airgapped.md](02-installatie-airgapped.md). Container-images komen niet via GitHub; die moeten via jullie eigen importroute in de interne registry.

## Risico's en open punten

- **Niet gevonden:** een door NVIDIA ondersteunde manier om NVLink-gebrugde PCIe-kaarten over meerdere VM's te verdelen.
- **Niet gevonden:** een garantie van NVIDIA dat GPU-geheugen wordt gewist wanneer een passthrough-GPU naar een andere VM gaat.
- **Niet geverifieerd:** of H200 in een KubeVirt-VM zonder extra instellingen start. Bij GPU's met grote BAR's zijn problemen gemeld met andere hypervisors.
- **Niet geverifieerd:** per CVE in welke upstream-versie van KubeVirt de fix zit, behalve CVE-2026-13318 (in v1.10.0).
- **Tegenspraak in bronnen:** de KubeVirt-gebruikersdocumentatie beschrijft een ingebouwde beveiliging op host devices die niet in de code van v1.10.0 staat.

## Volgende stappen

1. Voer de controles uit onder [Eerst controleren](#eerst-controleren).
2. Beslis welke node de proef krijgt en of inference daar weg kan.
3. Volg het proefplan in [04-migratie-jupyterhub.md](04-migratie-jupyterhub.md).

Mogelijk vervolgonderzoek: Kata Containers met GPU passthrough, waarbij JupyterHub kan blijven.
