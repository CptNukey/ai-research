# 7. KubeVirt met DRA: werking, MIG en opzet

Markering: **G** = gedocumenteerd, **A** = afgeleid (eigen conclusie). `[Bn]` verwijst naar [bronnen.md](bronnen.md).

Toegevoegd op 2026-12-11. Bouwt voort op de DRA-sectie in [hoofdstuk 1](01-gpu-opties.md#dra-dynamic-resource-allocation) en op [03-dra.md](../2026-12-gpu-opsplitsen/03-dra.md) uit het onderzoek naar GPU opsplitsen. Wat daar staat (ResourceSlice, DeviceClass, claims in het algemeen, quota) wordt hier niet herhaald.

**Alle commando's en configuratie in dit hoofdstuk zijn niet getest.** Versies: KubeVirt v1.10.0, NVIDIA DRA driver v0.5.1, GPU Operator v26.7.3.

## Antwoord

**Met DRA krijgt een VM een hele GPU, geen deel van een GPU. MIG blijft bruikbaar voor containers, maar een MIG-slice naar een VM kan met de NVIDIA DRA driver niet. Wil je VM's met een deel van een GPU, dan blijft MIG-backed vGPU uit [hoofdstuk 6](06-vgpu-met-mig-combineren.md) de route.** Overstappen naar DRA vraagt wel een andere opzet: de device plugin gaat weg, de GPU Operator wisselt van `ClusterPolicy` naar `GPUCluster`, en pods met `nvidia.com/...`-resources moeten naar claims.

| Vraag | Antwoord | | Bron |
|---|---|---|---|
| Hoe geeft KubeVirt een GPU via DRA? | De VM verwijst naar een `ResourceClaimTemplate`. KubeVirt zet die claim in de virt-launcher-pod, Kubernetes kiest een device, de driver zet de GPU op `vfio-pci` en levert de apparaatbestanden plus een metadata-bestand met het PCI-adres. KubeVirt bouwt daarmee de libvirt-definitie. | G | B3, B6, B54 |
| Status | KubeVirt: Beta, standaard aan sinds v1.9.0. NVIDIA-driver: de twee schakelaars voor VM's (`PassthroughSupport`, `DeviceMetadata`) zijn Alpha en standaard uit. De `GPUCluster` van de GPU Operator is "experimental". | G | B3, B52, B51 |
| Deel van een GPU naar een VM | Niet met de NVIDIA-driver. NVIDIA's procedure geeft alleen hele GPU's; MIG valt er uitdrukkelijk buiten. In de code van v0.5.1 staat geen vGPU-, mdev- of SR-IOV-ondersteuning. KubeVirt zelf kan wel een vGPU (mdev) via DRA koppelen als een driver die aanbiedt. | G, A | B54, B52, B6 |
| MIG-slices voor containers | Ja. Statische MIG staat standaard aan: je maakt de slices zelf vóór de driver start. `DynamicMIG` is Alpha. | G | B52 |
| MIG en VM-GPU's op één node | Waarschijnlijk wel, per GPU: een GPU met MIG-slices voor containers, een GPU zonder MIG voor VM's. Volgt uit de code, niet uit de documentatie. | A | B52 |
| `DynamicMIG` met VM's | Nee. `DynamicMIG` en `PassthroughSupport` sluiten elkaar uit; de driver start niet met beide. | G | B52 |
| Containers en VM's op dezelfde node | Ja (niet bij de device plugin), met een race tussen een container-claim en een VM-claim op dezelfde GPU. | G | B54, B52 |
| Device plugin op dezelfde node | Nee. De driver ondersteunt dat niet. | G | B52 |
| Live migratie | Nee, net als bij andere passthrough. | G | B54 |
| Alles anders opzetten? | Ja, zie [Wat er anders wordt](#wat-er-anders-wordt). | G, A | B51, B55 |

## Hoe het werkt

```mermaid
sequenceDiagram
    participant D as DRA-driver op de node
    participant S as API-server en scheduler
    participant K as KubeVirt
    participant L as kubelet en virt-launcher
    D->>S: ResourceSlice met devices: gpu, mig en vfio
    K->>S: virt-launcher-pod met de claim uit de ResourceClaimTemplate
    S->>S: scheduler kiest een vrij vfio-device (eventueel met CEL-selector)
    L->>D: NodePrepareResources
    D->>D: GPU van nvidia naar vfio-pci, apparaatbestanden en metadata-bestand
    L->>L: virt-launcher leest het PCI-adres, libvirt hangt de GPU aan de VM
    L->>D: NodeUnprepareResources bij stoppen, GPU terug naar nvidia
```

**De driver.** De NVIDIA DRA driver publiceert per node één ResourceSlice met drie soorten devices onder dezelfde driver `gpu.nvidia.com`: `gpu` (hele GPU, DeviceClass `gpu.nvidia.com`), `mig` (slice, `mig.nvidia.com`) en `vfio` (hele GPU voor passthrough, `vfio.gpu.nvidia.com`). **G** [B52] Met `PassthroughSupport` staat elke geschikte GPU zonder MIG-slices er twee keer in, als `gpu` en als `vfio`. Het is dezelfde hardware. Na de voorbereiding van een claim haalt de driver de andere variant uit de lijst. **G** [B52, B54] De driver bindt de GPU pas aan `vfio-pci` als de claim wordt voorbereid, en zet hem terug bij het opruimen. **G** [B54] Daarom mag niets op de host `/dev/nvidia*` open hebben (zie [Beperkingen](#beperkingen-en-valkuilen)).

**KubeVirt.** De velden in de VM (voorbeeld: [dra-vm-gpu.yaml](voorbeelden/dra-vm-gpu.yaml)):

- `spec.template.spec.resourceClaims[]`: `name` en `resourceClaimTemplateName` (of `resourceClaimName` voor een claim die je zelf aanmaakt).
- `spec.template.spec.domain.devices.gpus[]`: `name`, `claimName` (verwijst naar `resourceClaims[].name`) en `requestName` (naam van de request in de template). Zonder `deviceName`.

Regels uit de code van v1.10.0 **G** [B6]:

- Geen `permittedHostDevices` nodig; die controle slaat KubeVirt over bij DRA-GPU's.
- Alle claims uit `gpus` en `hostDevices` moeten in `resourceClaims` staan, en elk paar `claimName`/`requestName` mag maar één keer voorkomen.
- Per request leest KubeVirt precies één metadata-bestand en dus één device. Wil je twee GPU's, maak dan twee requests.
- Heeft de driver een `mdevUUID` in het metadata-bestand gezet, dan koppelt KubeVirt een vGPU (mdev); anders gebruikt het `pciBusID` en koppelt het een PCI-device. Staat geen van beide erin, dan faalt de start.
- Een VM mag DRA-GPU's niet mengen met device-plugin-GPU's. **G** [B54]

**Het metadata-bestand.** KubeVirt weet welk PCI-device het moet aanhangen door een JSON-bestand uit de pod te lezen (KEP-5304). Het pad in v1.10.0 is `/var/run/kubernetes.io/dra-device-attributes/resourceclaimtemplates/<claim-in-de-vm>/<request>/<driver>-metadata.json`. Het bestand bevat dezelfde gegevens in meerdere `apiVersion`'s; KubeVirt v1.10.0 neemt de eerste die het kent (`v1alpha1`), en driver v0.5.1 schrijft `v1beta1` en `v1alpha1`. **G** [B6, B52] Volgens de KEP is dit werk van de driver en is er geen Kubernetes-featuregate nodig. **G** [B56] Dat het in de driver `DeviceMetadata` heet en Alpha is, blijft een eigen schakelaar van NVIDIA. **G** [B52]

## MIG bij DRA

```mermaid
flowchart TD
    N[Node met DRA-driver] --> A["GPU A: MIG aan, slices aangemaakt"]
    N --> B["GPU B: MIG uit"]
    A --> A1["mig.nvidia.com: alleen containers"]
    B --> B1["gpu.nvidia.com: hele GPU voor een container"]
    B --> B2["vfio.gpu.nvidia.com: hele GPU voor een VM"]
    B1 -.-|"zelfde hardware, niet tegelijk"| B2
```

**Containers.** Statische MIG werkt zonder feature gate. De slices moeten bestaan vóór de kubelet plugin van de driver start; de driver neemt een momentopname bij het starten en vindt latere slices pas na een herstart van de plugin. **G** [B52] Elke slice is een device met `profile` (bijvoorbeeld `1g.18gb`) en `parentUUID`. Een GPU waarop MIG aan staat maar geen slices zijn, wordt voor zover uit de code te lezen niet als hele GPU aangeboden, en er zijn ook geen slices om aan te bieden. **A** [B52] Voorbeeld: [dra-mig-container.yaml](voorbeelden/dra-mig-container.yaml). Meerdere slices van dezelfde GPU in één claim vraag je met `matchAttribute: gpu.nvidia.com/parentUUID`. **G** [B52]

Op H200 overleven MIG-modus en slices geen herstart ([hoofdstuk 5](05-gpu-delen-mig-vgpu.md#na-een-herstart-is-alles-weg)). Met `GPUCluster` zit er geen MIG Manager in de operator-onderdelen die DRA gebruikt; de pagina noemt vooraf aangemaakte MIG-devices of het Alpha-`DynamicMIG`. **G** [B55] Reken er dus op dat je de slices zelf bij het opstarten aanmaakt, vóór de kubelet plugin van de DRA-driver (bijvoorbeeld in een systemd-unit). **A**

**Dynamisch.** `DynamicMIG` (Alpha) laat de driver slices aanmaken en weghalen op verzoek. Het sluit `PassthroughSupport`, `MPSSupport` en `NVMLDeviceHealthCheck` uit, dus niet te gebruiken op een driver die ook VM's bedient. Op Kubernetes 1.34 en 1.35 vraagt het ook de gate `DRAPartitionableDevices` op API-server en scheduler; die staat vanaf 1.36 standaard aan. Slices die de driver niet zelf maakte, verwijdert hij bij het starten. **G** [B52, B58]

**VM's.** De driver biedt een GPU met MIG-slices niet als `vfio`-device aan (`vfioEnabled` geldt alleen voor een GPU zonder slices, in de code van v0.5.1). **A** [B52] Een MIG-slice naar een VM gaat dus niet via DRA. Voor VM's op een deel van een GPU blijft alleen MIG-backed vGPU met de device plugin: [hoofdstuk 6](06-vgpu-met-mig-combineren.md). Dat vraagt een node in VM-modus met de vGPU Manager, en past niet op dezelfde node als de DRA-driver. De driver controleert bij een VFIO-claim bovendien dat er geen SR-IOV-VF's op de GPU staan, dus een GPU die je met SR-IOV in vGPU-VF's hebt gesplitst, kan niet via DRA als passthrough-GPU dienen. **A** [B11, B52]

**Wat er bij een MIG-slice in een VM-claim gebeurt** (vervolgvraag van 14-12-2026). Dat de KubeVirt-pagina alleen "GPU" noemt, is geen verborgen mogelijkheid: de pagina beschrijft alleen passthrough van hele GPU's met VFIO en noemt MIG, vGPU en gedeelde devices niet. **G** [B3] NVIDIA's MIG-gids (driver v0.5.1) beschrijft slices voor containers en zegt niets over VM's. **G** [B72] Wat ervan te verwachten is, volgt uit de code. Niets hiervan is getest.

| Stap | Wat de code doet | Bron |
|---|---|---|
| Wat KubeVirt van een claim nodig heeft | Uit de metadata van het device haalt KubeVirt een PCI-adres (dat wordt een hostdev) of een `mdevUUID`. Het controleert niet welk soort device het is; de admitter kijkt alleen of de verwijzingen kloppen. **G** | B6 |
| Wat een MIG-slice heeft | Een slice is een deel binnen één PCI-functie van de GPU en heeft geen eigen PCI-adres of mdev. **A** | B52 |
| Wat de driver aanbiedt | Een slice (DeviceClass `mig.nvidia.com`) krijgt de PCI-attributen van de **bovenliggende GPU**. De driver zet geen VFIO klaar voor een slice: `vfioEnabled` geldt alleen voor een GPU zonder slices. **G** | B52 |
| Wat KubeVirt dan zou proberen | De bovenliggende GPU als PCI-hostdev koppelen. Het doet dat met `managed: no`, dus libvirt haalt de GPU niet zelf van de NVIDIA-driver af. **G** | B6 |
| Verwachte uitkomst | De VM start niet, omdat de GPU niet aan `vfio-pci` hangt. Een lopende pod raakt zijn GPU niet kwijt. **A** | B6, B52 |

De code van de driver bevat bij de ondersteuning voor passthrough een opmerking dat MIG-ondersteuning nog moet komen ("Support MIGs as part of the PartitionableDevices integration with the PassthroughSupport feature gate"). Die staat in v0.5.1 en in de ontwikkelbranch van 14-12-2026. **G** [B52, B53] Een planning, een issue of de vorm waarin het komt, is niet gevonden. Of het dan om een slice zonder vGPU zou gaan, is niet te zeggen: een VM heeft een PCI-functie of mdev nodig, en die levert alleen vGPU. **A** In de ontwikkelbranch staat nog geen vGPU-, mdev- of SR-IOV-code. **G** [B53]

Wat KubeVirt zelf wel kan: een mdev-device via DRA koppelen als de driver het attribuut `mdevUUID` publiceert. **G** [B6] Een driver die MIG-backed vGPU's zo aanbiedt, is niet gevonden. **Niet gevonden**

**Gemengd op één node (per GPU).** Het volgende volgt uit de code, niet uit documentatie; niet getest:

| GPU | MIG | Aangeboden als | Gebruik |
|---|---|---|---|
| A | aan, met slices | `mig` | Inference-containers |
| B | uit | `gpu` en `vfio` (zelfde hardware) | VM's, of een container met de hele GPU |

Om te voorkomen dat een container met een hele GPU de GPU voor VM's inpikt, zet je het quotum voor `gpu.nvidia.com` in de containernamespaces op 0 (zie [03-dra.md](../2026-12-gpu-opsplitsen/03-dra.md#5-voorbeeld)). **A**

## Wat er anders wordt

| Onderdeel | Nu (device plugin) | Met DRA | | Bron |
|---|---|---|---|---|
| GPU Operator | `ClusterPolicy` | `GPUCluster`. Beide kunnen niet naast elkaar: de operator geeft een fout. NVIDIA beschrijft alleen een nieuwe installatie; een overstap op een bestaande installatie staat er niet. | G | B51, B55 |
| Onderdelen van de operator | Device plugin, sandbox device plugin, vGPU Device Manager, MIG Manager | `GPUCluster` heeft alleen de driver, DRA, DCGM, DCGM-exporter en de validator. De anderen horen bij `ClusterPolicy` (zo staan de node-labels in de operatorcode). De vGPU-route uit hoofdstuk 5 en 6 heeft de sandbox device plugin en de vGPU Device Manager nodig en past dus niet bij `GPUCluster`. | A | B51, B55 |
| Resourcenamen | `nvidia.com/gpu`, `nvidia.com/mig-...` | Verdwijnen op DRA-nodes. Pods vragen een claim, of je laat eigen DeviceClasses een resourcenaam geven (`DRAExtendedResource`: beta en aan vanaf Kubernetes 1.36, stabiel in 1.37 [B59]; uitleg in [03-dra.md](../2026-12-gpu-opsplitsen/03-dra.md)). | G | B59 |
| MIG-slices maken | MIG Manager van de operator | Zelf, vóór de DRA-plugin start (zie boven) | A | B55 |
| Driver op de host | Operator of zelf | Via de `NVIDIADriver`-resource of vooraf geïnstalleerd; `GPUCluster` beheert hem niet zelf | G | B55 |
| Monitoring | DCGM-exporter op alle GPU-nodes | Niet op nodes met VFIO-passthrough: ze houden de GPU open. In het CRD zet je ze voor de hele `GPUCluster` uit. | G | B54 |
| KubeVirt | `permittedHostDevices` per GPU-model | Weg voor DRA-GPU's; `GPUsWithDRA` staat in v1.10.0 aan | G | B3, B6 |
| Rechten | Beleid [blokkeer-gpu-in-pods.yaml](voorbeelden/blokkeer-gpu-in-pods.yaml) weigert pods met de passthrough-resource | Dat beleid kijkt naar resourcenamen en ziet claims niet. Laat alleen beheerders `ResourceClaimTemplates` en `DeviceClass`-quota's aanmaken. | A | eigen voorbeeld |

Per node uitzetten van DCGM kan misschien met de node-labels `nvidia.com/gpu.deploy.dcgm-dra` en `nvidia.com/gpu.deploy.dcgm-exporter-dra`: de operator laat een label dat al een waarde heeft staan. **A** [B51] Niet getest.

**Een tussenvorm** is de zelfstandige Helm-chart van de driver naast een `ClusterPolicy` waarin de device plugin op die nodes uit staat. De driverdocumentatie noemt een node selector of taint om de device plugin buiten die nodes te houden en `nvidiaDriverRoot=/run/nvidia/driver` voor een door de operator beheerde driver. **G** [B52] Of dat samengaat met de vGPU Manager of KubeVirt-device-plugin op andere nodes van hetzelfde cluster, is niet uitgezocht.

## Opzet

Alleen voor een proef op een eigen node of testcluster. Er is niets uitgevoerd.

**Voorwaarden** **G** [B52, B54]

| Wat | Waarde |
|---|---|
| Kubernetes | 1.34.2 of nieuwer. Op 1.34 kan KubeVirts `ImageVolume` VM's met een `containerDisk` blokkeren (KubeVirt-issue 17460); 1.35 of nieuwer voorkomt dat. |
| KubeVirt | v1.8.0 of nieuwer; v1.8.x vraagt de gate `GPUsWithDRA`, vanaf v1.9.0 staat die aan |
| NVIDIA-driver | 580 of nieuwer voor de GPU Operator (de driver zelf noemt 565 voor een handmatige installatie) |
| Container runtime | CDI aan (standaard in containerd 2.0 en nieuwer, CRI-O 1.27 en nieuwer); NVIDIA Container Toolkit 1.18.0 of nieuwer. Voor RKE2 niet nagegaan. |
| Host | Bare metal, CPU-virtualisatie en IOMMU aan in de firmware, kernelparameter `intel_iommu=on` of `amd_iommu=on`. De plugin start niet met `PassthroughSupport` als IOMMU uit staat. |
| Overig | Helm 3.8+, NFD 0.18.2+. Op de host: Xorg uit, `nvidia-device-plugin` niet op deze nodes. |

**Stappen** (route A: GPU Operator)

1. **Kies een testnode of testcluster.** `ClusterPolicy` weghalen om `GPUCluster` te kunnen gebruiken stopt de GPU-onderdelen van de operator en dus de GPU-toegang van alle GPU-pods op het cluster. Plan dit niet op de productienode. Terugdraaien: `GPUCluster` verwijderen en `ClusterPolicy` opnieuw aanmaken (zie hoofdstuk 2 en 5); reken op herstart van GPU-onderdelen. **A**
2. **Installeer de operator als `GPUCluster`.** NVIDIA noemt voor v26.7.3 de waarden `clusterPolicy.deployCR=false`, `gpuCluster.deployCR=true` en `driver.nvidiaDriverCRD.enabled=true` (of `driver.enabled=false` voor een driver op de host), en `draDriver.computeDomains.enabled=false` als je geen Multi-Node NVLink hebt. **G** [B55] De driverversie (`draDriver.version`, standaard `v0.5.1`) en de registry (`draDriver.repository`) zijn waarden in de chart. **G** [B51] Wijs `repository` voor een air-gapped omgeving naar de interne registry.
3. **Zet passthrough aan.** Patch: [gpucluster-passthrough-patch.yaml](voorbeelden/gpucluster-passthrough-patch.yaml). Dit zet `PassthroughSupport` en `DeviceMetadata` aan en DCGM en DCGM-exporter uit. Wacht tot `kubectl get gpucluster gpu-cluster` `ready` toont. **G** [B54]
4. **KubeVirt.** Voor v1.10.0 is niets nodig. Op v1.8.x voeg je `GPUsWithDRA` toe aan `spec.configuration.developerConfiguration.featureGates`. **G** [B54]
5. **Controleer.** `kubectl get deviceclass` toont `gpu.nvidia.com`, `mig.nvidia.com` en `vfio.gpu.nvidia.com`; `kubectl get resourceslice` toont de devices van de node. **G** [B52]
6. **Label de nodes** en gebruik `nodeSelector`, zoals in de voorbeelden: `kubectl label node <node-naam> gpu-modus=vfio` voor VM's en `gpu-modus=container` voor containers. Dat voorkomt de race. **G** [B54]
7. **Maak de templates en de VM:** [dra-vfio-claimtemplates.yaml](voorbeelden/dra-vfio-claimtemplates.yaml) en [dra-vm-gpu.yaml](voorbeelden/dra-vm-gpu.yaml). De template moet in de namespace van de VM staan.
8. **Controleer de VM.** De ResourceClaim toont `allocated,reserved`. In de VM installeer je zelf de NVIDIA-driver (de operator doet dat niet) en draai je `nvidia-smi -L`. **G** [B54]

**Route B: zelfstandige chart.** [dra-driver-helm-values.yaml](voorbeelden/dra-driver-helm-values.yaml), met chart 0.5.1 (`oci://registry.k8s.io/dra-driver-nvidia/charts/dra-driver-nvidia-gpu`) en image `registry.k8s.io/dra-driver-nvidia/dra-driver-nvidia-gpu:v0.5.1`, gespiegeld naar de interne registry. **G** [B52] De lijst staat in [images.txt](voorbeelden/images.txt). Op de ontwikkelbranch (v0.6.0-dev) staat `enableAPIDevice` standaard aan en volstaat een gewone claim; voor v0.5.1 houd je de `VfioDeviceConfig` aan. **G** [B53]

**Meerdere GPU's in één VM.** Maak per GPU een named request ([voorbeeld 3](voorbeelden/dra-vfio-claimtemplates.yaml)). Op HGX en NVL-systemen met NVSwitch kan `FabricManagerPartitioning` (Alpha) de claim beperken tot een geldige partitie, met `matchAttribute: gpu.nvidia.com/partition2`; de node moet dat attribuut adverteren en Fabric Manager moet met `FABRIC_MODE=1` draaien. **G** [B54] Niet gevonden: een manier om GPU's met een NVLink-brug (PCIe-kaarten) samen toe te wijzen.

## Beperkingen en valkuilen

| Wat gaat er mis | Oorzaak en aanpak | | Bron |
|---|---|---|---|
| VM blijft in `ContainerCreating`, kubelet meldt `NodePrepareResources ... DeadlineExceeded` | Een proces op de host houdt `/dev/nvidia*` open, dus de GPU kan niet naar `vfio-pci`. Zoek het met een lus over `/proc/[0-9]*/fd/*` (staat in de gids van de driver) en stop de dienst. Logs: `kubectl logs -n dra-driver-nvidia-gpu -l dra-driver-nvidia-gpu-component=kubelet-plugin -c gpus` | G | B52 |
| Een van twee pods faalt met `allocatable not found for device` | De race: container-claim en VM-claim kregen dezelfde GPU. Aanpak: serieel indienen, aparte nodes of labels met `nodeSelector`. | G | B52, B54 |
| `nvidia-persistenced` | Vanaf driver v0.4.0 schakelt de driver persistence mode zelf uit en weer aan; stoppen is niet nodig | G | B52 |
| DCGM en DCGM-exporter | Uit op VFIO-nodes. DCGM 4.5.0 en nieuwer kan de GPU zelf vrijgeven; de exporter heeft daarvoor een experimentele instelling | G | B52 |
| VM blijft `Pending` | Claim, template en VM moeten in dezelfde namespace staan; controleer `kubectl describe resourceclaim` en de ResourceSlice | G | B54 |
| Guest ziet geen GPU | Elk `gpus`-item heeft een uniek `claimName`/`requestName`-paar nodig; de guest-driver moet bij de guest-kernel passen | G | B54 |
| Live migratie | Niet mogelijk met een passthrough-GPU | G | B54 |

## Voor- en nadelen

| # | Voordeel | | Bron |
|---|---|---|---|
| 1 | Containers en VM's kunnen op één node, per GPU gekozen; geen aparte nodes verplicht | G | B54 |
| 2 | De GPU wordt pas aan `vfio-pci` gebonden bij gebruik en daarna teruggezet; geen vaste VFIO-binding op de node | G | B54 |
| 3 | GPU kiezen op eigenschappen (model, geheugen) met CEL, zonder resourcenaam per model en zonder `permittedHostDevices` | G | B52, B6 |
| 4 | Eén mechanisme (claims) voor containers, MIG-slices en VM's; quota per DeviceClass | G | B52 |
| 5 | KubeVirt-kant is Beta en staat aan | G | B3 |

| # | Nadeel | | Bron |
|---|---|---|---|
| 1 | **Een VM krijgt een hele GPU.** Geen MIG-slice, geen vGPU. Dat is wat de vraag juist wilde vermijden. | G, A | B54, B52 |
| 2 | NVIDIA-kant is Alpha (`PassthroughSupport`, `DeviceMetadata`); de `GPUCluster` is "experimental" | G | B52, B51 |
| 3 | Overstap is een nieuwe installatie: `ClusterPolicy` en `GPUCluster` kunnen niet samen, en de device plugin moet weg | G | B51, B55 |
| 4 | Alle bestaande GPU-pods moeten naar claims (of eigen DeviceClasses met resourcenaam) | G | B52 |
| 5 | De vGPU-route (hoofdstuk 5 en 6) past niet in hetzelfde cluster als `GPUCluster` | A | B51, B55 |
| 6 | `DynamicMIG` kan niet naast VM-passthrough; statische MIG vraagt zelf aanmaken na elke herstart | G, A | B52, B55 |
| 7 | Race tussen container- en VM-claim; beheer met labels en quota | G | B54 |
| 8 | Geen DCGM-monitoring van de operator op VFIO-nodes; geen live migratie | G | B54 |
| 9 | Een storing op de host (open `/dev/nvidia*`) laat de VM hangen bij het starten | G | B52 |
| 10 | Het metadata-formaat is nog in beweging: KubeVirt v1.10.0 leest alleen `v1alpha1`, en bij een nieuwe driver- of KubeVirt-versie kan dat niet meer passen | A | B6, B52, B56 |

## Advies

- **Voor het doel (een VM met een deel van een GPU) lost DRA niets op.** Blijf bij MIG-backed vGPU met de device plugin ([hoofdstuk 6](06-vgpu-met-mig-combineren.md)). **A**
- **DRA is wel interessant** als je VM's met een hele GPU wilt én inference-containers met MIG op dezelfde node, of als je later per GPU wilt wisselen. Dat is een ander aanbod dan nu gevraagd. **A**
- **Wacht tot de NVIDIA-kant Beta is** en een driver vGPU of MIG-backed devices voor VM's aanbiedt. KubeVirt kan een mdev-device via DRA al koppelen. Een planning van NVIDIA daarvoor is niet gevonden. **A**
- **Wil je het toch proberen,** doe dat op een apart testcluster of een node die je helemaal naar `GPUCluster` mag zetten, niet naast de productie-installatie.

## Open punten

- **Niet getest** op hardware of cluster; alle YAML is alleen op schema gecontroleerd (zie [README](README.md#voorbeelden)).
- **Niet geverifieerd:** welke Kubernetes-versie de metadata-bestanden nodig heeft met driver v0.5.1. De KEP noemt geen cluster-featuregate (Alpha in 1.36, Beta in 1.37); de Kubernetes-pagina zegt "Beta sinds 1.37" en vraagt versie 1.37 voor haar eigen voorbeeld; NVIDIA noemt alleen 1.34.2 of nieuwer. Hier is het uitgangspunt dat de driver het afhandelt. **A** [B56, B57, B54]
- **Tegenspraak in bronnen:** de KEP noemt het pad `/var/run/dra-device-attributes/...`; de Kubernetes-pagina en de code van KubeVirt v1.10.0 gebruiken `/var/run/kubernetes.io/dra-device-attributes/...`. De code is leidend. [B56, B57, B6]
- **Niet uitgezocht:** de overige images van de `GPUCluster`-route (driver, container toolkit, validator), of CDI aan staat in jullie RKE2-containerd, en of de zelfstandige chart naast `ClusterPolicy` samengaat met vGPU-nodes.
- **Niet gevonden:** een expliciete vermelding van H200 in de documentatie van de DRA driver (de voorbeelden gebruiken A100; voor VFIO staan "data center GPU's" als eis). **G** [B52]
- **Niet gevonden:** NVIDIA-documentatie die zegt dat een GPU met MIG-slices op dezelfde node als een VFIO-GPU werkt; het volgt alleen uit de code van v0.5.1.
- **Niet getest:** wat KubeVirt precies doet bij een claim op `mig.nvidia.com` (zie de alinea over een MIG-slice in een VM-claim onder [MIG bij DRA](#mig-bij-dra)). De verwachte mislukte start is afgeleid uit de code.
- **Niet gevonden:** een planning van NVIDIA voor MIG bij VFIO-passthrough, naast de opmerking in de code.
