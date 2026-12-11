# 1. GPU's in KubeVirt: de opties

Markering: **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

## Hoe een GPU in een VM komt

KubeVirt draait elke VM in een gewone pod (`virt-launcher`) met libvirt en QEMU erin. Een GPU gaat via VFIO van de host naar de VM.

```mermaid
flowchart LR
    subgraph Node
      GPU[Fysieke GPU] --> VFIO[vfio-pci driver]
      VFIO --> DP[Sandbox device plugin]
      DP -->|resource nvidia.com/...| Kubelet
      Kubelet --> L[virt-launcher pod]
      subgraph L[virt-launcher pod]
        VM[VM met eigen NVIDIA-driver]
      end
    end
```

1. De VFIO Manager van de GPU Operator bindt de GPU aan `vfio-pci` in plaats van aan de NVIDIA-driver. **G** [B11]
2. De sandbox device plugin meldt de GPU als resource, bijvoorbeeld `nvidia.com/<NAAM>`. **G** [B11]
3. De beheerder zet die resource in `permittedHostDevices` van de KubeVirt CR. **G** [B2, B11]
4. De VM vraagt de GPU aan onder `spec.domain.devices.gpus`. **G** [B2]
5. De NVIDIA-driver in de VM installeer je zelf; de operator doet dat niet. **G** [B11]

Voor `devices.gpus` is geen feature gate nodig (`GPU` is GA). Voor `devices.hostDevices` is de Alpha-gate `HostDevices` nodig. **G** [B6]

## Vergelijking

| Route | Eenheid per VM | Volwassenheid | Voorwaarden | Oordeel |
|---|---|---|---|---|
| PCI passthrough via device plugin | hele GPU('s) | ondersteund | IOMMU; node in `vm-passthrough` | **Aanbevolen** |
| vGPU (ook MIG-backed) | deel van een GPU | via GPU Operator alleen kernel < 6.0; nieuwer kan met eigen werk | NVIDIA-licentie, licentieserver | De route om een GPU te delen, zie [hoofdstuk 5](05-gpu-delen-mig-vgpu.md) |
| Passthrough via DRA | hele GPU('s) | driver: Alpha; KubeVirt: Beta | DRA driver in plaats van device plugin | Volgen, niet voor productie |
| MIG zonder vGPU | n.v.t. voor VM's | n.v.t. | alleen containers | Geen optie voor VM's (**A**) |

## Passthrough

- Op Ubuntu 22.04, 24.04 en 26.04, met KubeVirt 0.36 of nieuwer. **G** [B12]
- De GPU is exclusief van de VM zolang die draait. Een uitgeschakelde VM geeft de GPU vrij. **A**
- De host kan de GPU niet monitoren; dat kan alleen vanuit de VM. **G** [B15]
- Geen live migratie. **G** [B6]
- Een VM met een hele H200 kan daarbinnen zelf MIG aanzetten, als de gebruiker daar rechten voor heeft. Dat verdeelt de GPU niet over meerdere VM's. **A**

## Eén workloadtype per node

Het label `nvidia.com/gpu.workload.config` op een node heeft de waarde `container`, `vm-passthrough` of `vm-vgpu`. Zonder label geldt `container`. Mengen op één node wordt niet ondersteund. **G** [B11]

Op een `vm-passthrough`-node draait de operator geen NVIDIA-driver, device plugin, container toolkit of DCGM exporter. **G** [B14]

Gevolg voor een cluster met één node: alle GPU-containers op die node verliezen hun GPU zodra je de node omzet. **A**

Technisch kun je buiten de operator om sommige GPU's handmatig aan `vfio-pci` binden en de rest aan de NVIDIA-driver houden. NVIDIA ondersteunt dat niet in de operator en het is hier niet getest. Niet aanbevolen. **A**

## NVLink: controleer dit eerst

NVIDIA schrijft voor dat alle GPU's die direct via NVLink verbonden zijn, bij passthrough naar dezelfde VM gaan. **G** [B15]

Geef je een VM maar een deel van zo'n groep, dan treedt bij het starten een onherstelbare XID 74-fout op. De NVLink-status op de fysieke GPU's raakt corrupt tot een GPU-reset of herstart van de host. **G** [B16]

| Hardware | Betekenis |
|---|---|
| H200 NVL (PCIe) zonder brug | Elke GPU kan los naar een VM (**A**) |
| H200 NVL met 2-way of 4-way brug [B17] | De hele brug-groep naar één VM (**G** [B15]) |
| HGX H200 (NVSwitch) | Aparte virtualisatiemodellen met Fabric Manager; voor VM's met 1 GPU moeten de NVLinks van die GPU uit (**G** [B18]) |

Wil je de GPU's los gebruiken en zit er een brug op, dan is de brug verwijderen de voor de hand liggende uitweg. Dat is een hardwarewijziging en kost bandbreedte voor modellen die over meerdere GPU's verdeeld draaien. Overleg eerst met de hardwareleverancier. **A**

NVLink alleen in software uitschakelen vanuit de VM is geen beveiligingsgrens: wie root is in de VM, beheert de driver. **A**

## vGPU

- Op de vGPU-lijst van de GPU Operator staat H200 NVL wel, HGX H200 niet. **G** [B12]
- De GPU Operator ondersteunt KubeVirt met vGPU alleen op kernels ouder dan 6.0, zoals Ubuntu 22.04. **G** [B12]
- Op Ubuntu 24.04 en nieuwer kan KubeVirt v1.10.0 de vGPU's wel gebruiken, maar je maakt ze zelf aan. **G** [B2, B6]
- SR-IOV moet aan in de BIOS (Ampere en nieuwer). **G** [B11]

Uitwerking, formaten, licentie en stappen: [05-gpu-delen-mig-vgpu.md](05-gpu-delen-mig-vgpu.md).

## DRA (Dynamic Resource Allocation)

KubeVirt ondersteunt GPU's via DRA als Beta, standaard aan sinds v1.9. **G** [B3] GPU Operator 26.7.0 voegde passthrough via de DRA driver toe. **G** [B13]

Wat het interessant maakt: de driver kan een GPU op aanvraag wisselen tussen de NVIDIA-driver en `vfio-pci`. Containers en VM's kunnen zo op dezelfde node draaien. **G** [B19]

Waarom nog niet:

- De feature gates `PassthroughSupport` en `DeviceMetadata` zijn Alpha en standaard uit. **G** [B19]
- De gewone device plugin mag niet op dezelfde node draaien, dus alle GPU-workloads moeten over naar DRA-claims. **G** [B19]
- Een container-claim en een VM-claim kunnen dezelfde GPU toegewezen krijgen; een van beide faalt dan. **G** [B13, B19]
- Niet te combineren met `DynamicMIG` of `NVMLDeviceHealthCheck`. **G** [B19]
- Geen enkel proces op de host mag de GPU open hebben tijdens het wisselen. **G** [B19]
- De DRA-variant van de operator (`GPUCluster`) kan niet naast `ClusterPolicy` bestaan, en vraagt Kubernetes 1.34.2+ en driver 580+. **G** [B13]

De gids [B19] komt van de ontwikkelbranch (na v0.5.1). Controleer de details tegen de versie die je installeert.

Uitwerking (werking, MIG, opzet, voor- en nadelen): [07-dra-met-kubevirt.md](07-dra-met-kubevirt.md). Kort: een VM krijgt via DRA een hele GPU, geen deel van een GPU.
