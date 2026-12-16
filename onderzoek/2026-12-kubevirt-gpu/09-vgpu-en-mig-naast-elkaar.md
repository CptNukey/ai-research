# 9. Eén kaart vGPU op MIG-slices en drie kaarten alleen MIG

Markering: **G** = gedocumenteerd (documentatie of broncode), **A** = afgeleid (eigen conclusie). `[Bn]` verwijst naar [bronnen.md](bronnen.md).

Toegevoegd op 2026-12-14. Bouwt voort op [hoofdstuk 5](05-gpu-delen-mig-vgpu.md) (route A), [hoofdstuk 6](06-vgpu-met-mig-combineren.md) (MIG-backed vGPU) en [hoofdstuk 7](07-dra-met-kubevirt.md) (DRA).

**Alle commando's en configuratie in dit hoofdstuk zijn niet getest.** De twee voorbeeldbestanden zijn alleen gecontroleerd tegen de Helm-chart van de GPU Operator v26.7.3, de velden van de MIG Manager en het Kubernetes-schema.

## Antwoord

**Op één node kan dat met de GPU Operator niet.** De operator kiest per node wat er draait: containers, VM's met passthrough of VM's met vGPU. Dat geldt voor alle GPU's van de node, niet per kaart. **G** [B11, B51] Eén kaart met vGPU op MIG-slices en drie kaarten met alleen MIG-slices voor containers kan dus alleen op **twee verschillende nodes**.

Binnen één type kan de indeling wel per kaart verschillen: op een containernode drie kaarten in MIG-slices en één hele kaart, op een vGPU-node één kaart in kleine vGPU's en de andere in grote. **G** [B41, B71]

| Wat je heeft | Wat past | Zie |
|---|---|---|
| Twee servers (of een server met 1 GPU en een met 3) | Eén soort node voor vGPU op MIG-slices, één soort voor containers met MIG-slices | [Opzet](#opzet-met-twee-soorten-nodes) |
| Eén server met 4 GPU's, VM-aanbod voorop | Alle kaarten vGPU op MIG-slices, per kaart een eigen indeling; ook inference in VM's | [Opties](#opties-op-één-server) |
| Eén server met 4 GPU's, containers voorop | Alle kaarten MIG voor containers; geen VM's | [Opties](#opties-op-één-server) |
| Eén server met 4 GPU's, beide nodig | DRA: 3 kaarten MIG voor containers, 1 kaart hele GPU voor een VM. Geen vGPU en Alpha | [Hoofdstuk 7](07-dra-met-kubevirt.md) |
| Eén server met 4 GPU's, beide nodig, met vGPU | Een VM-laag: de server als vGPU-node en een VM met 3 GPU's in passthrough als containernode. Niet gevalideerd; alleen H200 NVL. | [Hoofdstuk 12](12-server-splitsen-met-kvm.md) |

## Waarom het niet per kaart kan

De operator zet op elke node de labels `nvidia.com/gpu.deploy.*` die bij het type van die node horen. Het type komt uit het label `nvidia.com/gpu.workload.config` (`container`, `vm-passthrough` of `vm-vgpu`). Heeft een node geen label, dan is het `container`; zonder `sandboxWorkloads.enabled` negeert de operator het label helemaal. **G** [B51, B11]

| Onderdeel | `container` | `vm-passthrough` | `vm-vgpu` |
|---|---|---|---|
| Datacenter-driver, container toolkit, device plugin | ja | nee | nee |
| MIG Manager | ja, bij een MIG-geschikte GPU | nee | nee |
| DCGM en DCGM-exporter | ja | nee | nee |
| vGPU Manager en vGPU Device Manager | nee | nee | ja |
| Sandbox device plugin | nee | ja | ja |
| VFIO Manager | nee | ja | nee |

Bron: de tabel `gpuStateLabels` in `controllers/state_manager.go`, v26.7.3 (de MIG Manager wordt in de code van de node-labeling per MIG-geschikte GPU toegevoegd). **G** [B51]

```mermaid
flowchart TD
    CP[Eén ClusterPolicy] --> L{Label gpu.workload.config op de node}
    L -- "container (standaard)" --> C["Containernode: datacenter-driver, container toolkit, device plugin, MIG Manager"]
    L -- "vm-vgpu" --> V["vGPU-node: vGPU Manager, vGPU Device Manager, sandbox device plugin"]
    C --> C1["Alle kaarten van de node: MIG-slices of hele GPU's (label mig.config)"]
    V --> V1["Alle kaarten van de node: vGPU op MIG-slices (label vgpu.config)"]
```

Drie dingen maken dat je het niet kunt omzeilen:

- NVIDIA schrijft dat een node containers, passthrough-VM's óf vGPU-VM's draait, maar geen combinatie daarvan. **G** [B11]
- De operator haalt `gpu.deploy.*`-labels weg die niet bij het type horen, ook als je ze zelf zet. **G** [B51] Het label `nvidia.com/gpu.deploy.operands=false` zet alle onderdelen van de operator uit, maar geldt voor de hele node. **G** [B51]
- De vGPU Manager komt in de plaats van de datacenter-driver. **G** [B11] Een host heeft maar één NVIDIA-kerneldriver, dus de containerkaarten zouden dezelfde vGPU Manager moeten gebruiken. **A** Dat NVIDIA containers op een host met vGPU Manager ondersteunt, is niet gevonden. **Niet gevonden**

## Wat per kaart wel kan

Binnen een node-type kies je per kaart een andere indeling.

| Onderdeel | Hoe | Voorbeeld |
|---|---|---|
| vGPU Device Manager (v0.5.2) | Per entry `devices: [0]` of `devices: all`, eventueel `device-filter` op het PCI-device-ID. Een kaart die geen entry matcht, blijft ongemoeid. **G** [B41] | Configuratie `per-gpu-verschillend` in [vgpu-device-manager-gemengd.yaml](voorbeelden/vgpu-device-manager-gemengd.yaml) |
| MIG Manager (mig-parted v0.15.2) | Per entry `devices: [0, 1, 2]` en `mig-enabled: true` of `false`, met `mig-devices` per profiel. **G** [B71] | Indeling `drie-klein-een-heel` in [mig-config-containernode.yaml](voorbeelden/mig-config-containernode.yaml) |

Het nummer bij `devices` is de volgorde waarin de tool de kaarten vindt (op PCI-adres of via NVML). Controleer met `lspci -d 10de:` en `nvidia-smi -L` dat nummer 3 de kaart is die je bedoelt. **G** [B41, B71]

Op een vGPU-node waar je alleen kaart 0 instelt, blijven de andere kaarten ongebruikt: een containernode-onderdeel ontbreekt daar, dus containers kunnen ze niet gebruiken. **A** [B51, B41]

## Opzet met twee soorten nodes

Voorwaarden:

- Twee GPU-nodes in één cluster. Eén wordt de vGPU-node, de ander de containernode.
- Voor de vGPU-node geldt route A uit [hoofdstuk 5](05-gpu-delen-mig-vgpu.md#route-a-kernel-ouder-dan-60) (kernel ouder dan 6.0, vGPU Manager-image, licentie en licentieserver uit [hoofdstuk 8](08-kosten-vgpu-op-mig.md)). Voor de containernode is die kernelbeperking niet genoemd. **A** [B12]
- Een licentie hoort bij de server waarin de GPU's zitten. **G** [B67] Een licentieserver is alleen nodig voor de vGPU-driver. **G** [B68] Of de kaarten op de containernode zonder AI Enterprise-software een licentie nodig hebben, is niet gevonden ([hoofdstuk 8](08-kosten-vgpu-op-mig.md#open-punten)).

**Stappen**

1. **Maak de twee ConfigMaps** in de namespace van de operator.

```bash
kubectl apply -f voorbeelden/mig-config-containernode.yaml
kubectl apply -f voorbeelden/vgpu-device-manager-gemengd.yaml
```

2. **Werk de operator bij** met [gpu-operator-twee-nodetypes-values.yaml](voorbeelden/gpu-operator-twee-nodetypes-values.yaml). Dit zet `sandboxWorkloads.enabled` aan, `mig.strategy` op `mixed` en verwijst naar de twee ConfigMaps.

> **Waarschuwing:** `mig.strategy: mixed` verandert resourcenamen. `nvidia.com/gpu` betekent daarna een hele GPU en slices heten `nvidia.com/mig-<profiel>`; bestaande workloads kunnen `Pending` raken. **A** [B14] Zie [GPU opsplitsen](../2026-12-gpu-opsplitsen/01-mig.md#2-strategie-single-of-mixed). Of `sandboxWorkloads` achteraf aanzetten wordt ondersteund, is niet gevonden: de huidige pagina zegt er niets over en de pagina van GPU Operator 1.11.0 (een technische preview) zei dat het niet kon. **Niet gevonden** [B11, B70] Doe dit eerst op een testcluster.

```bash
helm upgrade <release-naam> <pad-naar>/gpu-operator-v26.7.3.tgz -n gpu-operator --reuse-values \
  -f voorbeelden/gpu-operator-twee-nodetypes-values.yaml
```

Terugdraaien: `helm rollback <release-naam> <vorige-revisie> -n gpu-operator`.

3. **Maak de vGPU-node.** Schaal eerst alle GPU-pods op de node naar 0.

> **Waarschuwing:** alle GPU-containers op deze node verliezen hun GPU en de node kan een herstart nodig hebben. **A**

```bash
kubectl label node <node-naam-vgpu> nvidia.com/vgpu.config=zeven-kleine --overwrite
kubectl label node <node-naam-vgpu> nvidia.com/gpu.workload.config=vm-vgpu --overwrite
kubectl label node <node-naam-vgpu> gpu-modus=vgpu --overwrite
```

Terugdraaien: alle GPU-VM's stoppen, dan `nvidia.com/gpu.workload.config=container` zetten.

4. **Stel de containernode in.** Een node zonder label is al een containernode.

> **Waarschuwing:** stop eerst het GPU-werk op de betrokken kaarten. De MIG Manager eist dat er geen gebruikerswerk draait op GPU's die veranderen en slaat een GPU over die al de gewenste indeling heeft. **G** (zie [GPU opsplitsen, toepassen](../2026-12-gpu-opsplitsen/01-mig.md#4-toepassen))

```bash
kubectl label node <node-naam-container> nvidia.com/mig.config=drie-klein-een-heel --overwrite
kubectl label node <node-naam-container> gpu-modus=container --overwrite
kubectl get node <node-naam-container> -L nvidia.com/mig.config.state -w
```

Terugdraaien: `nvidia.com/mig.config=all-disabled`. De operator zet dat label zelf op MIG-geschikte nodes als de standaard `all-disabled` is; op een vGPU-node doet het label niets omdat daar geen MIG Manager draait. **G** [B51]

5. **Geef de vGPU-resources vrij in KubeVirt** met [kubevirt-vgpu-mig-gemengd.yaml](voorbeelden/kubevirt-vgpu-mig-gemengd.yaml) en laat VM's met `nodeSelector: gpu-modus: vgpu` naar de vGPU-node gaan.
6. **Controleer.**

```bash
kubectl get nodes -L nvidia.com/gpu.workload.config,nvidia.com/vgpu.config,nvidia.com/mig.config,gpu-modus
kubectl get node <node-naam-vgpu> -o json | jq '.status.allocatable | with_entries(select(.key | startswith("nvidia.com/")))'
kubectl get node <node-naam-container> -o json | jq '.status.allocatable | with_entries(select(.key | startswith("nvidia.com/")))'
```

Op de vGPU-node verwacht je resources als `nvidia.com/NVIDIA_H200-1-18C` (hoofdstuk 6), op de containernode `nvidia.com/mig-1g.18gb` en bij de hele kaart `nvidia.com/gpu`. **A** [B14]

## Wat je nodig hebt zonder internet

| Onderdeel | Versie | Vindplaats |
|---|---|---|
| Helm-chart `gpu-operator` | v26.7.3 | Dezelfde chart als de huidige installatie; de bron staat ook in `deployments/gpu-operator` van de GitHub-repository `NVIDIA/gpu-operator`, tag v26.7.3 |
| Images voor de containernode: driver, container toolkit, device plugin, MIG Manager, DCGM-exporter | zie [images.txt](voorbeelden/images.txt) | `nvcr.io/nvidia/` |
| Images voor de vGPU-node: vGPU Device Manager, sandbox device plugin, zelfgebouwde vGPU Manager | zie [images.txt](voorbeelden/images.txt) en [hoofdstuk 5](05-gpu-delen-mig-vgpu.md#route-a-kernel-ouder-dan-60) | `nvcr.io/nvidia/` en eigen registry |
| De twee ConfigMaps en het Helm-bestand | in deze map | [voorbeelden](voorbeelden/) |

De versies komen uit `values.yaml` van de chart v26.7.3. **G** [B14] Het driver-image krijgt van de operator een OS-achtervoegsel achter de tag. **G** [B51] Welke waarde dat wordt (bijvoorbeeld `ubuntu22.04`), hangt van de node af.

## Opties op één server

| Optie | Wat je krijgt | Wat je inlevert | Bron |
|---|---|---|---|
| **Alles containers** (indeling `drie-klein-een-heel` of `alle-klein`) | MIG-slices voor onderzoekers en inference op dezelfde node | Geen VM's; gebruikers delen de kernel van de node. Zie [onderzoekswerkplek](../2026-12-onderzoekswerkplek/README.md). | G [B51] |
| **Alles vGPU op MIG-slices**, per kaart een eigen indeling | VM's in meerdere maten, bijvoorbeeld `per-gpu-verschillend`: kaarten 0 en 1 klein, 2 en 3 groot | Geen GPU-containers; inference ook in een VM met een grote vGPU, eigen driver en licentie in elke VM | G [B11, B41]; A |
| **DRA** ([hoofdstuk 7](07-dra-met-kubevirt.md)) | Containers met statische MIG-slices op de ene kaart, een VM met een hele GPU op de andere | Geen vGPU en geen deel van een GPU voor een VM; Alpha; `GPUCluster` in plaats van `ClusterPolicy` | G, A [B52, B54] |
| **Wisselen per periode** met het label | Dag-VM's, nacht-inference | Elke wissel stopt werk en kan een herstart vragen. Niet aanbevolen. | A ([hoofdstuk 6](06-vgpu-met-mig-combineren.md#een-vm-aanbod-naast-inference)) |
| **Zelf de host inrichten** met vGPU Manager en toch containers op andere kaarten | Niet gevonden bij NVIDIA; de operator ondersteunt het niet. Niet aanbevolen. | | Niet gevonden |
| **De server splitsen:** host als vGPU-node, een VM met 3 GPU's in passthrough als containernode ([hoofdstuk 12](12-server-splitsen-met-kvm.md)) | Twee nodes op één server: MIG-slices voor containers en MIG-backed vGPU voor VM's | Alle onderdelen zijn gedocumenteerd, de combinatie niet; VM-laag en vaste verdeling; alleen kansrijk met H200 NVL zonder bruggen die de verdeling doorsnijden. **Niet getest.** | A [B100, B101, B102, B103] |

**Onderzocht in [hoofdstuk 12](12-server-splitsen-met-kvm.md) (16-12-2026):** de server in twee worker-VM's splitsen kan niet als de vGPU-node ook een VM wordt (geen nested virtualization bij vGPU). De omgekeerde indeling, met de vGPU Manager op de server en een VM met 3 GPU's in passthrough als containernode, is denkbaar maar niet door NVIDIA als geheel beschreven of gevalideerd, en **niet getest**.

## Wat het kost

Met twee soorten nodes heeft alleen de vGPU-node een licentieserver nodig, naast de licenties uit [hoofdstuk 8](08-kosten-vgpu-op-mig.md). Een licentie is aan de server gebonden waarin de GPU's zitten, dus een licentie van de ene node geldt niet voor de kaarten van de andere. **A** [B67]

## Open punten

- **Niet gevonden:** een uitdrukkelijke NVIDIA-zin over een mix van MIG-containers en vGPU op één node, naast "niet een combinatie".
- **Niet gevonden:** of `sandboxWorkloads` achteraf aanzetten op een bestaand cluster wordt ondersteund.
- **Niet gevonden:** of NVIDIA containers op een host met vGPU Manager ondersteunt.
- **Niet geverifieerd:** dat de nummering van `devices` overeenkomt met de fysieke kaarten; controleer dit op de node.
- **Niet getest:** alles in dit hoofdstuk. De voorbeelden zijn alleen op schema en sleutels gecontroleerd.
- **Niet gevonden:** een NVIDIA-bron voor de combinatie van passthrough en vGPU in één server met een containernode als VM. Zie [hoofdstuk 12](12-server-splitsen-met-kvm.md#open-punten).
