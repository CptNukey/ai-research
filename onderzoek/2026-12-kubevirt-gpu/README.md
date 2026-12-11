# KubeVirt met NVIDIA H200: dichtgezette GPU-VM's voor onderzoekers

**Status:** afgerond (bureauonderzoek, niet getest op hardware)
**Laatst bijgewerkt:** 2026-12-11
**Versies:** KubeVirt v1.10.0 · CDI v1.67.0 · NVIDIA GPU Operator v26.7.3 · vGPU Device Manager v0.5.2 · NVIDIA AI Enterprise 8.x/9.x (documentatie) · NVIDIA DRA driver v0.5.1 · Kubernetes 1.35–1.37

## Vraag

Kan KubeVirt H200-GPU's aan VM's geven, zodat onderzoekers een dichtgezette GPU-VM krijgen in plaats van JupyterHub? Hoe werkt dat, wat zijn de beperkingen en hoe hard je het?

Vervolgvraag (8-12-2026): kan een VM ook een MIG-slice of een ander deel van een GPU krijgen? Een hele GPU per VM is niet gewenst.

Vervolgvraag (11-12-2026): kan vGPU ook met MIG gecombineerd worden, en kan dat met KubeVirt? Doel: een VM-achtig aanbod voor gebruikers.

## Antwoord en advies

**Ja. Een VM hoeft geen hele GPU te krijgen: met NVIDIA vGPU kan elke VM een MIG-slice krijgen, tot 7 VM's per H200.** Gewone PCI passthrough kan alleen hele GPU's geven. Uitwerking: [05-gpu-delen-mig-vgpu.md](05-gpu-delen-mig-vgpu.md).

**Vervolg (11-12-2026): vGPU en MIG combineren kan en werkt met KubeVirt (MIG-backed vGPU). Je kunt verschillende formaten naast elkaar op één H200 zetten. MIG-backed en time-sliced op dezelfde GPU kan niet.** Uitwerking: [06-vgpu-met-mig-combineren.md](06-vgpu-met-mig-combineren.md).

Of het past, hangt af van drie dingen:

1. **Licentie.** vGPU vraagt NVIDIA AI Enterprise en een eigen licentieserver. Bij H200 NVL is de licentie inbegrepen, bij HGX H200 niet.
2. **Kernel.** Met een kernel ouder dan 6.0 doet de GPU Operator het werk. Op Ubuntu 24.04 of nieuwer kan het ook, maar maak je de slices zelf aan, kies je één formaat per node en val je buiten wat NVIDIA voor KubeVirt vermeldt.
3. **Eén modus per node.** De node is óf voor GPU-containers óf voor GPU-VM's. Inference in containers (zoals vLLM) kan niet op dezelfde node GPU's gebruiken.

Voorbeeld voor een server met 4 H200 NVL:

| Situatie | Maximaal gelijktijdig |
|---|---|
| **vGPU, MIG-slices van 18 GB** | **28 VM's** |
| vGPU, MIG-slices van 35 GB | 12 of 16 VM's (2g of 1g) |
| vGPU, MIG-slices van 71 GB | 8 VM's |
| Passthrough, geen NVLink-brug | 4 VM's met elk 1 GPU |
| Passthrough, twee 2-way bruggen | 2 VM's met elk 2 GPU's |
| Passthrough, één 4-way brug | 1 VM met 4 GPU's |
| Containers met MIG (zonder VM) | tot 28 slices |

**Advies**

- **Ga voor MIG-backed vGPU,** met één formaat om mee te beginnen.
- **Controleer eerst** welk type H200 je hebt, welke kernel de node draait en of de licentie te activeren is.
- **Doe een proef op een node die helemaal naar VM-modus kan**, niet op een node met productie-inference.
- **Vervang JupyterHub nog niet** voordat de proef slaagt, ook de herstart en het terugdraaien.
- **Geef onderzoekers geen standaard KubeVirt-rechten.** Wie de Kubernetes-rol `edit` heeft, krijgt standaard ook console, VNC, port-forward, schijfexport en het aanmaken van VM's. Zie [03-hardening.md](03-hardening.md).
- **Krijg je geen licentie,** dan is de keuze: één VM per GPU die meerdere gebruikers delen, of een geharde JupyterHub met MIG.

## Eerst controleren

Deze commando's lezen alleen. **Niet getest** op jullie omgeving.

```bash
# Type GPU: "H200 NVL" is de PCIe-kaart, "H200" zonder NVL het HGX-bord
kubectl exec -n gpu-operator <driver-pod> -- nvidia-smi --query-gpu=name,pci.bus_id --format=csv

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

En organisatorisch: hoeveel onderzoekers hebben tegelijk een GPU nodig, hoeveel GPU-geheugen per persoon, en kan de licentie geactiveerd worden?

```mermaid
flowchart TD
    A[GPU-VM's voor onderzoekers] --> D{Mag de node volledig naar VM-modus?}
    D -- nee --> E[Aparte node, of JupyterHub houden]
    D -- ja --> L{Licentie voor vGPU?}
    L -- ja --> K{Kernel ouder dan 6.0?}
    K -- ja --> RA[MIG-slices via de GPU Operator]
    K -- nee --> RB[MIG-slices zelf aanmaken, 1 formaat per node]
    L -- nee --> P[Passthrough: hele GPU per VM, eventueel gedeeld door meerdere gebruikers]
```

## Scope en aannames

- On-premises, air-gapped Kubernetes (RKE2) op Ubuntu, met Cilium als CNI en de NVIDIA GPU Operator (`ClusterPolicy`).
- NVIDIA H200. Onbekend of het PCIe-kaarten (H200 NVL) of een HGX-bord is, en welke Ubuntu-versie draait.
- Doel: afgeschermde GPU-VM's voor onderzoekers als vervanging van JupyterHub, liefst met een deel van een GPU per VM.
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
| 10 | H200 kan met MIG-backed vGPU tot 7 VM's per GPU bedienen | G | B27 |
| 11 | H200 NVL heeft 5 jaar AI Enterprise inbegrepen, HGX H200 niet | G | B34 |
| 12 | Een VM met vGPU zonder licentie zakt na 20 minuten naar vrijwel geen rekenkracht | G | B31 |
| 13 | KubeVirt v1.10.0 kan SR-IOV vGPU's (Ubuntu 24.04+) gebruiken, maar maakt ze niet aan | G | B2, B6 |
| 14 | NVIDIA's vGPU Device Manager en KubeVirt device plugin werken niet met die SR-IOV vGPU's | A | B41, B42 |
| 15 | MIG-modus en slices overleven op H200 geen herstart | G | B38 |
| 16 | NVIDIA noemt gelijke én gemengde MIG-backed indelingen op één GPU ondersteund; niet elke combinatie is geldig | G | B29 |
| 17 | MIG-backed en time-sliced kunnen niet op dezelfde GPU: voor time-sliced moet MIG uit, en de vGPU Device Manager weigert de mix. NVIDIA schrijft het nergens uitdrukkelijk | G | B48, B49, B41 |
| 18 | Bij route A krijgt elk vGPU-type een eigen resource, dus een VM kan zijn formaat kiezen | A | B42, B2 |
| 19 | NVIDIA's licentiepagina spreekt zichzelf tegen over de telling (per vGPU of 16 per GPU) | G | B32 |

## Hoofdstukken

| Bestand | Inhoud |
|---|---|
| [01-gpu-opties.md](01-gpu-opties.md) | Passthrough, vGPU, DRA, MIG en NVLink |
| [02-installatie-airgapped.md](02-installatie-airgapped.md) | Architectuur, images, installatiestappen, terugdraaien |
| [03-hardening.md](03-hardening.md) | Rechten, netwerk, VM-instellingen, GPU-risico's, CVE's |
| [04-migratie-jupyterhub.md](04-migratie-jupyterhub.md) | Wat je verliest en wint, alternatieven, proefplan |
| [05-gpu-delen-mig-vgpu.md](05-gpu-delen-mig-vgpu.md) | MIG-slices per VM: formaten, licentie, twee routes, stappen |
| [06-vgpu-met-mig-combineren.md](06-vgpu-met-mig-combineren.md) | MIG-backed vGPU: gemengde formaten, configuratie, beperkingen, VM-aanbod naast inference |

## Voorbeelden

| Bestand | Controle |
|---|---|
| [kubevirt-cr.yaml](voorbeelden/kubevirt-cr.yaml) | Tegen het CRD-schema van v1.10.0 |
| [vm-gpu.yaml](voorbeelden/vm-gpu.yaml) | Tegen het CRD-schema van v1.10.0 |
| [rbac-onderzoeker.yaml](voorbeelden/rbac-onderzoeker.yaml) | Tegen het Kubernetes 1.35-schema |
| [networkpolicy.yaml](voorbeelden/networkpolicy.yaml) | Tegen het Kubernetes 1.35-schema |
| [kubevirt-vgpu-mdev.yaml](voorbeelden/kubevirt-vgpu-mdev.yaml) | Tegen het CRD-schema van v1.10.0 (vGPU route A) |
| [kubevirt-vgpu-sriov.yaml](voorbeelden/kubevirt-vgpu-sriov.yaml) | Tegen het CRD-schema van v1.10.0 (vGPU route B) |
| [vgpu-device-manager-gemengd.yaml](voorbeelden/vgpu-device-manager-gemengd.yaml) | Kubernetes-schema, regels van vGPU Device Manager v0.5.2 nagebootst in Python, `ClusterPolicy`-patch tegen het CRD van v26.7.3 |
| [kubevirt-vgpu-mig-gemengd.yaml](voorbeelden/kubevirt-vgpu-mig-gemengd.yaml) | Tegen het CRD-schema van v1.10.0 (vGPU route A, meerdere formaten) |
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
| Alleen vGPU: vGPU Manager en guest driver | passend bij elkaar, bv. uit AI Enterprise Infra 9.1 | NVIDIA-licentieportaal (account nodig) |
| Alleen vGPU: Delegated License Service | niet opgezocht | NVIDIA-licentieportaal |

De volledige lijst staat in [02-installatie-airgapped.md](02-installatie-airgapped.md). Container-images komen niet via GitHub; die moeten via jullie eigen importroute in de interne registry.

## Risico's en open punten

- **Niet gevonden:** een door NVIDIA ondersteunde manier om NVLink-gebrugde PCIe-kaarten met passthrough over meerdere VM's te verdelen, en of bruggen bij MIG-backed vGPU hinderen.
- **Niet gevonden:** of NVIDIA support geeft op KubeVirt met vGPU op Ubuntu 24.04 of nieuwer.
- **Niet gevonden:** een garantie van NVIDIA dat GPU-geheugen wordt gewist wanneer een passthrough-GPU naar een andere VM gaat.
- **Niet geverifieerd:** of H200 in een KubeVirt-VM zonder extra instellingen start. Bij GPU's met grote BAR's zijn problemen gemeld met andere hypervisors.
- **Niet geverifieerd:** per CVE in welke upstream-versie van KubeVirt de fix zit, behalve CVE-2026-13318 (in v1.10.0).
- **Niet gevonden:** NVIDIA's lijst met geldige MIG-combinaties voor H200 (alleen een voorbeeld voor een B200).
- **Tegenspraak in bronnen:** NVIDIA's licentiepagina over hoeveel licenties een vGPU kost (per vGPU of 16 per GPU), zie [hoofdstuk 6](06-vgpu-met-mig-combineren.md#licentie-de-telling-is-onduidelijk).
- **Tegenspraak in bronnen:** de KubeVirt-gebruikersdocumentatie beschrijft een ingebouwde beveiliging op host devices die niet in de code van v1.10.0 staat.

## Volgende stappen

1. Voer de controles uit onder [Eerst controleren](#eerst-controleren).
2. Beslis welke node de proef krijgt en of inference daar weg kan.
3. Vraag de licentie-activatie aan en vraag NVIDIA of de leverancier naar support voor jullie combinatie, en hoeveel licenties je nodig hebt bij meerdere vGPU's per GPU.
4. Volg de proef in [05-gpu-delen-mig-vgpu.md](05-gpu-delen-mig-vgpu.md#proef).

Mogelijk vervolgonderzoek: Kata Containers met GPU passthrough, waarbij JupyterHub kan blijven.

## Wijzigingen

| Datum | Wat |
|---|---|
| 2026-12-08 | Eerste versie: passthrough |
| 2026-12-08 | Toegevoegd: een GPU delen met vGPU (hoofdstuk 5). Advies gewijzigd van passthrough naar MIG-backed vGPU, omdat een hele GPU per VM niet gewenst is. Gecorrigeerd: eerder stond dat vGPU op Ubuntu 24.04 en nieuwer afvalt; het kan technisch wel, buiten de GPU Operator om. |
| 2026-12-11 | Toegevoegd: vGPU en MIG combineren, gemengde formaten en een VM-aanbod naast inference (hoofdstuk 6). Gewijzigd in hoofdstuk 5: de licentietelling (NVIDIA's pagina is tegenstrijdig; eerder stond dat één licentie 16 vGPU's per GPU dekt) en de opmerking over P2P (alleen als fragment van een oudere pagina gelezen). Het advies is niet veranderd. |
