# KubeVirt met NVIDIA H200: dichtgezette GPU-VM's voor onderzoekers

**Status:** afgerond (bureauonderzoek, niet getest op hardware)
**Laatst bijgewerkt:** 2026-12-16
**Versies:** KubeVirt v1.10.0 · CDI v1.67.0 · NVIDIA GPU Operator v26.7.3 · vGPU Device Manager v0.5.2 · NVIDIA AI Enterprise 8.x/9.x (documentatie) · NVIDIA DRA driver v0.5.1 · MIG Manager (mig-parted) v0.15.2 · Kubernetes 1.35–1.37 · HAMi v2.11.1 · Harvester (SUSE Virtualization) v1.9.0 (hoofdstuk 11) · NVIDIA vGPU-software 20.x/21.0 en Fabric Manager (documentatie, hoofdstuk 12)

## Vraag

Kan KubeVirt H200-GPU's aan VM's geven, zodat onderzoekers een dichtgezette GPU-VM krijgen in plaats van JupyterHub? Hoe werkt dat, wat zijn de beperkingen en hoe hard je het?

Vervolgvraag (8-12-2026): kan een VM ook een MIG-slice of een ander deel van een GPU krijgen? Een hele GPU per VM is niet gewenst.

Vervolgvraag (11-12-2026): kan vGPU ook met MIG gecombineerd worden, en kan dat met KubeVirt? Doel: een VM-achtig aanbod voor gebruikers.

Vervolgvraag (11-12-2026, tweede): hoe werkt KubeVirt met Dynamic Resource Allocation (DRA), kan MIG dan nog of moet alles anders, en wat zijn opzet, voorbeelden, voor- en nadelen?

Vervolgvraag (14-12-2026): NVIDIA's documentatie van release 8 beschrijft MIG-backed vGPU; klopt het onderzoek daarmee en is het overal verwerkt?

Vervolgvraag (14-12-2026, tweede): wat kost het draaien van vGPU's op MIG-slices?

Vervolgvraag (14-12-2026, derde): hoe stel je de NVIDIA GPU Operator zo in dat één kaart vGPU's op MIG-slices draait en drie andere kaarten alleen MIG-slices, zonder vGPU?

Vervolgvraag (14-12-2026, vierde): de DRA-driver van NVIDIA ondersteunt MIG, de KubeVirt-pagina over DRA noemt alleen GPU's. Kan een VM via DRA dan een MIG-slice krijgen?

Vervolgvraag (14-12-2026, vijfde): klopt het dat alleen KubeVirt met vGPU op MIG-slices overblijft, dat daarvoor de hele node in vGPU-modus moet en dat daar geen containers met een MIG-slice naast kunnen? Schrijf de conclusie met alle referenties, alle mogelijkheden en waarom iets niet kan.

Vervolgvraag (15-12-2026): werkt KubeVirt ook op een andere manier om een GPU te delen dan met NVIDIA vGPU via de GPU Operator, bijvoorbeeld met HAMi?

Vervolgvraag (15-12-2026, tweede): biedt Harvester een oplossing om containers en KubeVirt-VM's op dezelfde node te draaien?

Vervolgvraag (15-12-2026, derde): maakt Open-IOV het mogelijk om MIG-slices met containers aan te bieden en KubeVirt-VM's op één node?

Vervolgvraag (16-12-2026): kun je op de server KVM installeren en twee nodes maken, één voor containers met MIG-slices op drie GPU's en één voor KubeVirt met vGPU's op één GPU? Kan dat met KVM?

## Antwoord en advies

**Ja. Een VM hoeft geen hele GPU te krijgen: met NVIDIA vGPU kan elke VM een MIG-slice krijgen, tot 7 VM's per H200.** Gewone PCI passthrough kan alleen hele GPU's geven. Uitwerking: [05-gpu-delen-mig-vgpu.md](05-gpu-delen-mig-vgpu.md).

**Vervolg (11-12-2026): vGPU en MIG combineren kan en werkt met KubeVirt (MIG-backed vGPU). Je kunt verschillende formaten naast elkaar op één H200 zetten. MIG-backed en time-sliced op dezelfde GPU kan niet.** Uitwerking: [06-vgpu-met-mig-combineren.md](06-vgpu-met-mig-combineren.md).

**Vervolg (11-12-2026, DRA): met DRA krijgt een VM een hele GPU, geen deel van een GPU. MIG blijft bruikbaar voor containers, maar een MIG-slice naar een VM kan met de NVIDIA DRA driver (v0.5.1) niet. Voor VM's met een deel van een GPU blijft MIG-backed vGPU met de device plugin nodig. Overstappen naar DRA is een nieuwe opzet (`GPUCluster` in plaats van `ClusterPolicy`, geen device plugin) en de NVIDIA-kant is Alpha.** Uitwerking: [07-dra-met-kubevirt.md](07-dra-met-kubevirt.md).

**Vervolg (14-12-2026, release 8.4): vGPU op MIG-slices (MIG-backed vGPU) staat zo in NVIDIA's documentatie van release 8.4 en 9.1 en blijft de route voor een VM met een deel van een GPU. Het advies is niet veranderd.** De beperking uit het DRA-vervolg (geen MIG-slice naar een VM) geldt alleen voor de NVIDIA DRA driver, niet voor MIG-backed vGPU met de device plugin. Nieuw gevonden: MIG-backed vGPU's doen geen P2P over NVLink; dat kan alleen met een time-sliced vGPU van een hele GPU. Zie [hoofdstuk 5](05-gpu-delen-mig-vgpu.md) en [hoofdstuk 6](06-vgpu-met-mig-combineren.md#wat-blijft-beperkt).

**Vervolg (14-12-2026, kosten): vGPU op MIG-slices heeft geen eigen prijs. Je betaalt een NVIDIA AI Enterprise-licentie per GPU; bij H200 NVL zit die 5 jaar in de prijs van de kaart, bij HGX H200 is de lijstprijs 4.500 dollar per GPU per jaar of 18.000 dollar voor 5 jaar.** Daarnaast heb je een eigen licentieserver (DLS) nodig. Of één licentie per GPU of per vGPU telt, is nog niet duidelijk. Het advies is niet veranderd. Uitwerking: [08-kosten-vgpu-op-mig.md](08-kosten-vgpu-op-mig.md).

**Vervolg (14-12-2026, GPU Operator): één kaart vGPU en drie kaarten alleen MIG kan niet op één node.** De operator kiest per node of die containers, passthrough-VM's of vGPU-VM's draait, niet per kaart. Het kan wel op twee nodes in één cluster: een vGPU-node met MIG-backed vGPU en een containernode met MIG-slices. Past dat niet (één server met vier kaarten), kies dan één type voor de hele node, of DRA met een hele GPU voor de VM. Uitwerking, opzet en twee voorbeeldbestanden: [09-vgpu-en-mig-naast-elkaar.md](09-vgpu-en-mig-naast-elkaar.md). Alles daarin is niet getest.

**Vervolg (14-12-2026, DRA en MIG-slice): nee, een VM krijgt via DRA geen MIG-slice.** De KubeVirt-pagina beschrijft alleen hele GPU's met VFIO en NVIDIA's MIG-gids alleen slices voor containers. KubeVirt heeft een PCI-adres of mdev nodig en een slice heeft geen van beide; de driver zet ook geen VFIO klaar voor een slice. In de code staat wel een opmerking dat MIG bij passthrough nog moet komen. Uitwerking: [07-dra-met-kubevirt.md](07-dra-met-kubevirt.md#mig-bij-dra). Niet getest.

**Vervolg (14-12-2026, conclusie): dat klopt, met twee kanttekeningen.** vGPU is de enige manier om een GPU over VM's te delen, maar er zijn twee soorten: MIG-backed (aanbevolen) en time-sliced. Op een node in vGPU-modus draaien ook geen containers met een hele GPU. Wat wel en niet kan, met de reden en de bronnen: [10-conclusie.md](10-conclusie.md).

**Vervolg (15-12-2026, andere routes en Harvester): voor een VM met een deel van een GPU blijft NVIDIA vGPU de enige bruikbare route; HAMi en NVIDIA's GPU Fractioning Operator werken alleen voor containers, Open-IOV (v1.0.x) draait volgens eigen opgave op Turing en Blackwell GB10 maar niet op Hopper, en NVIDIA's open-source vGPU-manager voor Nova is nog in ontwikkeling.** Open-IOV maakt "MIG-slices voor containers én KubeVirt-VM's op één node" nu niet mogelijk: het claimt de GPU exclusief, noemt MIG alleen als plan en heeft geen Kubernetes- of KubeVirt-integratie. Harvester v1.9.0 kan containers met GPU en vGPU-VM's in één cluster draaien, maar per node, met een label. Dat lost "op dezelfde node" niet op. Het advies is niet veranderd. Uitwerking, met wat niet gevonden is: [11-andere-routes-en-harvester.md](11-andere-routes-en-harvester.md). Niet getest.

**Vervolg (16-12-2026, server splitsen met KVM): het kan alleen als de server zelf de vGPU-node blijft en alleen de containernode een VM met 3 GPU's in passthrough wordt. Beide nodes als VM kan niet.** NVIDIA ondersteunt bij vGPU geen nested virtualization en gaat voor KubeVirt met GPU's uit van bare metal. Passthrough naast vGPU in één server mag met beperkingen (een GPU is het ene of het andere), en in een passthrough-VM werkt MIG zoals op bare metal. Of de combinatie als geheel werkt, is nergens beschreven of getest. Kansrijk alleen met H200 NVL zonder NVLink-bruggen die de 3+1-verdeling doorsnijden; met een HGX-bord zou ik het niet proberen. Het advies is niet veranderd. Uitwerking: [12-server-splitsen-met-kvm.md](12-server-splitsen-met-kvm.md). Niet getest.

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
| 16 | NVIDIA noemt gelijke én gemengde MIG-backed indelingen op één GPU ondersteund; niet elke combinatie is geldig (release 8.4 en 9.1) | G | B29, B60 |
| 17 | MIG-backed en time-sliced kunnen niet op dezelfde GPU: voor time-sliced moet MIG uit, en de vGPU Device Manager weigert de mix. NVIDIA schrijft het nergens uitdrukkelijk | G | B48, B49, B41 |
| 18 | Bij route A krijgt elk vGPU-type een eigen resource, dus een VM kan zijn formaat kiezen | A | B42, B2 |
| 19 | NVIDIA's licentiepagina spreekt zichzelf tegen over de telling (per vGPU of 16 per GPU) | G | B32 |
| 20 | KubeVirt v1.10.0 koppelt via DRA een PCI-device of, als de driver een `mdevUUID` geeft, een vGPU aan een VM; `permittedHostDevices` is dan niet nodig | G | B6, B3 |
| 21 | NVIDIA's procedure voor KubeVirt met DRA geeft alleen hele GPU's aan VM's; MIG valt er buiten | G | B54 |
| 22 | In de code van de NVIDIA DRA driver v0.5.1 staat geen vGPU-, mdev- of SR-IOV-ondersteuning, en een GPU met MIG-slices wordt niet als VFIO-device aangeboden | A | B52 |
| 23 | Statische MIG werkt met de DRA driver voor containers zonder feature gate; `DynamicMIG` is Alpha en sluit `PassthroughSupport` uit | G | B52 |
| 24 | Met DRA kunnen containers en VM's op één node, met een race tussen een container-claim en een VM-claim op dezelfde GPU; de device plugin mag er niet naast | G | B54, B52 |
| 25 | De GPU Operator bedient DRA via `GPUCluster`; `ClusterPolicy` en `GPUCluster` kunnen niet naast elkaar en NVIDIA beschrijft alleen een nieuwe installatie | G | B51, B55 |
| 26 | De vGPU-route (sandbox device plugin, vGPU Device Manager) hoort bij `ClusterPolicy` en past dus niet bij `GPUCluster` | A | B51, B55 |
| 27 | Metadata voor KubeVirt (KEP-5304) is werk van de driver, zonder Kubernetes-featuregate; NVIDIA's schakelaars `PassthroughSupport` en `DeviceMetadata` zijn Alpha | G | B56, B52 |
| 28 | MIG-backed vGPU's doen geen P2P over NVLink (ook niet bij NVSwitch); alleen time-sliced vGPU's met de hele framebuffer, op H200 H200-141C of H200X-141C (release 8.2 en 9.1) | G | B61, B62, B64 |
| 29 | NVIDIA's pagina's over MIG-backed vGPU voor release 8.4 en 9.1 komen overeen; de 8.4-pagina noemt H200 alleen bij de Windows-beperking en geeft geen H200-combinaties | G | B60, B29 |
| 30 | NVIDIA's lijstprijs voor AI Enterprise is 4.500 dollar per GPU per jaar, 18.000 dollar voor 5 jaar en 22.500 dollar eeuwigdurend met 5 jaar support (stand 2 september 2026) | G | B66 |
| 31 | vGPU for Compute, ook MIG-backed, valt onder AI Enterprise; de pagina's noemen geen toeslag of korting voor MIG-backed | G | B50, B66 |
| 32 | NVIDIA koopt per GPU en handhaaft per vGPU; hoeveel vGPU's één GPU-licentie dekt (16?) is niet uitdrukkelijk beantwoord | G, A | B67, B32 |
| 33 | De licentieserver (DLS) komt bij de AI Enterprise-pakketten, werkt offline met handmatig geüploade licenties en vraagt minimaal 4 vCPU's, 8 GB RAM en 15 GB schijf (DLS 4.0.0) | G | B68, B69 |
| 34 | Het workloadtype (`container`, `vm-passthrough`, `vm-vgpu`) geldt per node, via het label `nvidia.com/gpu.workload.config`; zonder label of zonder `sandboxWorkloads.enabled` is een node `container` (v26.7.3) | G | B11, B51 |
| 35 | Een `vm-vgpu`-node krijgt geen datacenter-driver, container toolkit, device plugin of MIG Manager; de operator haalt `gpu.deploy.*`-labels weg die niet bij het type horen | G | B51 |
| 36 | Binnen één type kan de indeling per kaart verschillen: `devices: [..]` in de vGPU Device Manager en in de MIG Manager; een kaart die geen entry matcht, blijft ongemoeid | G | B41, B71 |
| 37 | Eén kaart met vGPU op MIG-slices naast drie kaarten met alleen MIG-slices voor containers kan alleen op twee nodes | A | B11, B51 |
| 38 | De KubeVirt-pagina over DRA beschrijft alleen hele GPU's met VFIO; NVIDIA's MIG-gids (driver v0.5.1) beschrijft slices alleen voor containers | G | B3, B72 |
| 39 | KubeVirt haalt uit een DRA-claim alleen een PCI-adres of `mdevUUID` en controleert het soort device niet; een MIG-slice krijgt van de NVIDIA-driver de PCI-attributen van de bovenliggende GPU en geen VFIO; KubeVirt koppelt met `managed: no` | G | B6, B52 |
| 40 | Een claim op `mig.nvidia.com` in een VM-aanvraag zal waarschijnlijk niet starten, zonder dat een lopende pod zijn GPU kwijtraakt | A | B6, B52 |
| 41 | De code van de driver (v0.5.1 en `main` van 14-12-2026) bevat de opmerking dat MIG bij passthrough nog moet komen; een planning is niet gevonden en `main` heeft geen vGPU-, mdev- of SR-IOV-code | G | B52, B53 |
| 42 | NVIDIA's lijst met GPU's voor KubeVirt met vGPU noemt H200 NVL en H100 en niet HGX H200 (lijst gelezen via een samenvatting van de ophaaltool) | G | B12 |
| 43 | KubeVirt geeft een GPU aan een VM via PCI passthrough, mediated devices of SR-IOV vGPU; de gebruikersdocumentatie beschrijft geen manier om een GPU zonder vGPU over VM's te delen | G | B2 |
| 44 | HAMi v2.11.1 (CNCF Incubating) deelt GPU's alleen voor Kubernetes-pods, met een bibliotheek en `/etc/ld.so.preload` in de container; de repository noemt KubeVirt, VM's en libvirt niet | G | B74 |
| 45 | HAMi's eigen beveiligingsdocument noemt de begrenzing geen harde beveiligingsgrens tegen een workload met genoeg rechten | G | B74 |
| 46 | HAMi kan een VM geen deel van een GPU geven, omdat de hook in de container zit en een VM een eigen kernel en driver heeft | A | B74 |
| 47 | Open-IOV (v1.0.0 van 11-12-2026) wil vGPU zonder NVIDIA-licentie bieden door de GSP te emuleren (`vgsp.ko`, VFIO mdev). De wiki meldt CUDA-uitvoering in VM's op Turing TU104 en Blackwell GB10 (eigen opgave, niet onafhankelijk getest); nieuwsberichten en de README zeggen dat het doorsturen van GPU-werk nog niet af is (tegenspraak) | G | B75, B76, B77, B91, B92, B95 |
| 48 | NVIDIA werkt aan een open-source vGPU-manager voor de Nova-kerneldriver (patchreeks v2 van 14-09-2026); het is een lopende inspanning, meer verwacht voor Linux 7.5 | G | B78, B79, B80 |
| 49 | NVIDIA's GPU Fractioning Operator is open source, draait naast de GPU Operator en begrenst GPU-geheugen per container met MPS en CUDA 13.4; VM's worden niet genoemd, en versie en productiestatus ontbreken | G | B81 |
| 50 | Harvester heeft MIG-backed vGPU voor VM's sinds v1.7.0, voor A100, H100 en H200; de documentatie zegt niets over licenties of over containers op dezelfde GPU of node | G | B82, B88, B89 |
| 51 | Harvester v1.9.0 draait containers met een fysieke GPU naast vGPU-VM's in één cluster: externe Rancher, een label per node, de GPU Operator; de overige nodes blijven voor vGPU-VM's | G | B83, B84 |
| 52 | Harvester noemt MIG niet voor deze containers en zegt niet uitdrukkelijk of één node of GPU beide kan; het issue (#5321) staat op mijlpaal 1.10.0 | G | B83, B84, B85 |
| 53 | Harvester lost "containers en vGPU-VM's op één node" dus niet op: het label geldt per node, net als NVIDIA's workloadtype | A | B83, B84, B11 |
| 54 | Harvester wordt als eigen besturingssysteem op bare metal geïnstalleerd; de installatiepagina noemt installeren op een bestaand Kubernetes- of RKE2-cluster niet | G | B86 |
| 55 | Open-IOV noemt Hopper/datacenter (H100, H200 staan niet bij naam in de matrix) alleen als doel; MIG komt alleen voor als plan voor een MIG-bewust planningsbeleid | G | B94, B98 |
| 56 | Open-IOV's `vgsp.ko` claimt de GPU exclusief en koppelt de NVIDIA-hostdriver los zolang het draait; de documentatie zegt niets over containers | G | B96 |
| 57 | Een container kan die GPU dus niet tegelijk met Open-IOV-VM's gebruiken, en MIG-slices voor containers komen via de NVIDIA-hostdriver | A | B96 |
| 58 | Open-IOV: twee VM's tegelijk op één GPU getest (TU104); harde VRAM-quota, eerlijke verdeling tussen VM's, beveiligingshardening en een audit zijn nog open; het project beveelt audit en fuzzing aan vóór niet-vertrouwde gasten | G | B95, B97, B98 |
| 59 | Kubernetes, KubeVirt, containers en device plugin worden nergens in de Open-IOV-documentatie genoemd; gebruik van de mdev-types door KubeVirt is niet beschreven | G | B91, B92, B93, B95, B97, B98 |
| 60 | Open-IOV hangt af van interne NVIDIA-interfaces die niet gegarandeerd stabiel zijn; gevalideerd op driver 570.144 (TU104) en 580.178.04 en 580.196.07 (GB10) | G | B99 |
| 61 | Open-IOV maakt "MIG-slices voor containers en KubeVirt-VM's op één node" nu niet mogelijk; een verdeling per GPU is denkbaar maar nergens beschreven of getest | A | B94, B96, B98 |
| 62 | Passthrough naar Linux-gasten op ondersteunde hypervisors is een ondersteunde MIG-configuratie; in zo'n gast gelden dezelfde werkwijze, tools en MIG-profielen als op bare metal | G | B100, B101 |
| 63 | De GPU Operator is gevalideerd voor VM's met passthrough en voor VM's met vGPU; de pagina noemt geen hypervisor | G | B12 |
| 64 | De GPU Operator-documentatie voor KubeVirt neemt aan dat nodes die GPU-VM's draaien bare metal zijn, en zegt niets over nested virtualization | G | B11 |
| 65 | NVIDIA vGPU ondersteunt in het algemeen geen nested virtualization (een hypervisor in een gast-VM); er worden geen uitzonderingen genoemd; zo staat het in de release notes voor generic Linux KVM en voor Ubuntu | G | B104, B105 |
| 66 | Een vGPU-node als VM (KubeVirt in een VM) valt daarom buiten wat NVIDIA beschrijft en ondersteunt | A | B11, B104, B105 |
| 67 | Passthrough kan in één server naast vGPU, met beperkingen: een GPU is vGPU of passthrough, een VM niet beide, een passthrough-GPU is alleen vanuit de VM te monitoren, VT-d/IOMMU en SR-IOV staan aan in de BIOS, en via NVLink verbonden GPU's gaan naar dezelfde VM | G | B15, B102, B103 |
| 68 | Op KVM met de vGPU Manager op de host zet je een GPU van de nvidia-module naar vfio-pci (unbind-lock, unbind, driver_override, bind) en geef je hem met een `hostdev` aan een libvirt-VM | G | B102 |
| 69 | Ubuntu en RHEL (met KVM) zijn in de AI Enterprise-matrix van release 8.2 hypervisors voor vGPU for Compute, alleen single-node; de matrix koppelt geen GPU-model aan een hypervisor | G | B108 |
| 70 | Release 7.8 van de matrix sluit HGX-platforms met KVM uit voor vGPU for Compute; HGX B300 op Linux KVM is later toegevoegd (release 8.0 of 8.1); voor HGX H200 noemt release 8.2 het platform zonder hypervisor | G | B106, B107, B108 |
| 71 | Fabric Manager kent volledige passthrough, shared NVSwitch en vGPU; de standaardpartities voor HGX zijn 8, 4, 2 en 1 GPU's (ook voor H200); een partitie van 3 GPU's staat niet in de standaardtabellen | G | B18 |
| 72 | De gelezen delen van de Fabric Manager-gids zeggen niet of shared-NVSwitch-passthrough en vGPU op hetzelfde HGX-bord samen kunnen | G | B18 |
| 73 | Bij passthrough wordt het VM-geheugen volledig gereserveerd (NVIDIA's voorbeeld, alleen fragment gelezen) | G | B109 |
| 74 | Een forumvraag met vier A100 PCIe (twee in passthrough, twee voor MIG/vGPU) op Ubuntu 22.04 met KVM meldt dat de bindinstellingen niet werkten; het enige antwoord bevestigt niets en er staat geen oplossing | G | B110 |
| 75 | Een server als vGPU-node met een VM met 3 GPU's in passthrough als containernode kan twee Kubernetes-nodes opleveren, zodat de regel "één type per node" niet raakt; niet gevalideerd | A | B11, B12, B100, B101, B102 |
| 76 | Bij H200 NVL in NVLink-bruggen in paren snijdt een 3+1-verdeling een brug door; 2+2 niet | A | B15, B102 |

## Hoofdstukken

| Bestand | Inhoud |
|---|---|
| [01-gpu-opties.md](01-gpu-opties.md) | Passthrough, vGPU, DRA, MIG en NVLink |
| [02-installatie-airgapped.md](02-installatie-airgapped.md) | Architectuur, images, installatiestappen, terugdraaien |
| [03-hardening.md](03-hardening.md) | Rechten, netwerk, VM-instellingen, GPU-risico's, CVE's |
| [04-migratie-jupyterhub.md](04-migratie-jupyterhub.md) | Wat je verliest en wint, alternatieven, proefplan |
| [05-gpu-delen-mig-vgpu.md](05-gpu-delen-mig-vgpu.md) | MIG-slices per VM: formaten, licentie, twee routes, stappen |
| [06-vgpu-met-mig-combineren.md](06-vgpu-met-mig-combineren.md) | MIG-backed vGPU: gemengde formaten, configuratie, beperkingen, VM-aanbod naast inference |
| [07-dra-met-kubevirt.md](07-dra-met-kubevirt.md) | DRA met KubeVirt: werking, wat er met MIG kan, wat er anders wordt, opzet, voor- en nadelen |
| [08-kosten-vgpu-op-mig.md](08-kosten-vgpu-op-mig.md) | Kosten van vGPU op MIG-slices: lijstprijzen, telling per GPU en per vGPU, licentieserver, vragen voor de reseller |
| [09-vgpu-en-mig-naast-elkaar.md](09-vgpu-en-mig-naast-elkaar.md) | Eén kaart vGPU op MIG-slices en drie kaarten alleen MIG: waarom het per node is, opzet met twee soorten nodes, opties op één server |
| [10-conclusie.md](10-conclusie.md) | Conclusie: wat kan en wat niet kan met GPU's voor VM's en containers, met reden, bron en referentielijst |
| [11-andere-routes-en-harvester.md](11-andere-routes-en-harvester.md) | Andere routes om een GPU te delen (HAMi, Open-IOV, NVIDIA's open-source vGPU-werk, GPU Fractioning Operator) en Harvester: containers en VM's op één node |
| [12-server-splitsen-met-kvm.md](12-server-splitsen-met-kvm.md) | De server splitsen met KVM: containernode als VM met 3 GPU's in passthrough, vGPU-node op de server; wat kan en niet, H200 NVL en HGX, wat je inlevert, proefplan |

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
| [dra-vfio-claimtemplates.yaml](voorbeelden/dra-vfio-claimtemplates.yaml) | Kubernetes 1.35-schema (`resource.k8s.io/v1`); verwijzingen naar de VM nagegaan; `VfioDeviceConfig` volgt de gids van de driver en is niet schema-gecontroleerd |
| [dra-vm-gpu.yaml](voorbeelden/dra-vm-gpu.yaml) | Tegen het CRD-schema van v1.10.0 (DRA-velden `resourceClaims` en `gpus`) |
| [dra-mig-container.yaml](voorbeelden/dra-mig-container.yaml) | Kubernetes 1.35-schema |
| [dra-driver-helm-values.yaml](voorbeelden/dra-driver-helm-values.yaml) | Sleutels bestaan in `values.yaml` van chart 0.5.1, feature gates bestaan in de code van v0.5.1 en de verboden combinaties zijn vermeden |
| [gpucluster-passthrough-patch.yaml](voorbeelden/gpucluster-passthrough-patch.yaml) | Strikt tegen het `GPUCluster`-CRD van v26.7.3 |
| [blokkeer-gpu-in-pods.yaml](voorbeelden/blokkeer-gpu-in-pods.yaml) | Schema, plus de CEL-logica in 7 gevallen met `cel-python` |
| [gpu-operator-twee-nodetypes-values.yaml](voorbeelden/gpu-operator-twee-nodetypes-values.yaml) | Sleutels bestaan in `values.yaml` van de chart v26.7.3, verwijzingen naar de twee ConfigMaps nagegaan, typefout in een sleutel wordt afgewezen |
| [mig-config-containernode.yaml](voorbeelden/mig-config-containernode.yaml) | Kubernetes 1.35-schema, velden van mig-parted v0.15.2, MIG-profielen van H200 binnen 7 rekeneenheden en 8 geheugeneenheden, negatieve controles |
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
| Alleen vGPU: Delegated License Service | 4.0.0 (zie [hoofdstuk 8](08-kosten-vgpu-op-mig.md)) | NVIDIA-licentieportaal, bij de AI Enterprise-pakketten (account nodig) |
| Alleen DRA: NVIDIA DRA driver, image | v0.5.1 | `registry.k8s.io/dra-driver-nvidia/dra-driver-nvidia-gpu` (bij de GPU Operator: `nvcr.io/nvidia/dra-driver-nvidia-gpu`) |
| Alleen DRA: Helm-chart van de driver | 0.5.1 | `oci://registry.k8s.io/dra-driver-nvidia/charts/dra-driver-nvidia-gpu` |

De volledige lijst staat in [02-installatie-airgapped.md](02-installatie-airgapped.md). Container-images komen niet via GitHub; die moeten via jullie eigen importroute in de interne registry.

## Risico's en open punten

- **Niet gevonden:** een door NVIDIA ondersteunde manier om NVLink-gebrugde PCIe-kaarten met passthrough over meerdere VM's te verdelen, en of bruggen bij MIG-backed vGPU hinderen.
- **Niet gevonden:** of NVIDIA support geeft op KubeVirt met vGPU op Ubuntu 24.04 of nieuwer.
- **Niet gevonden:** een garantie van NVIDIA dat GPU-geheugen wordt gewist wanneer een passthrough-GPU naar een andere VM gaat.
- **Niet geverifieerd:** of H200 in een KubeVirt-VM zonder extra instellingen start. Bij GPU's met grote BAR's zijn problemen gemeld met andere hypervisors.
- **Niet geverifieerd:** per CVE in welke upstream-versie van KubeVirt de fix zit, behalve CVE-2026-13318 (in v1.10.0).
- **Niet gevonden:** NVIDIA's lijst met geldige MIG-combinaties voor H200 (alleen een voorbeeld voor een B200).
- **Niet gevonden:** hoeveel licenties de licentieserver toont per GPU (1 of 16 vGPU's), of GPU's zonder AI Enterprise-software een licentie nodig hebben, en prijzen in euro. Zie [hoofdstuk 8](08-kosten-vgpu-op-mig.md#open-punten).
- **Tegenspraak in bronnen:** NVIDIA's licentiepagina over hoeveel licenties een vGPU kost (per vGPU of 16 per GPU), zie [hoofdstuk 6](06-vgpu-met-mig-combineren.md#licentie-de-telling-is-onduidelijk).
- **Tegenspraak in bronnen:** de KubeVirt-gebruikersdocumentatie beschrijft een ingebouwde beveiliging op host devices die niet in de code van v1.10.0 staat.
- **Tegenspraak in bronnen:** het pad en het stadium van de DRA-metadata-bestanden verschillen tussen de KEP en de Kubernetes-documentatie; de code van KubeVirt v1.10.0 volgt de documentatie. Zie [hoofdstuk 7](07-dra-met-kubevirt.md#open-punten).
- **Niet getest, en deels alleen uit code afgeleid:** een GPU met MIG-slices voor containers naast een GPU zonder MIG voor VM's op dezelfde node (DRA).
- **Controleren:** NVIDIA's lijst voor KubeVirt met vGPU noemt H200 NVL, niet HGX H200. Zie [hoofdstuk 10](10-conclusie.md#wat-nog-open-staat).
- **Niet gevonden:** of `sandboxWorkloads` achteraf aanzetten op een bestaand cluster wordt ondersteund (de huidige pagina zwijgt, een oude versie zei nee), en of NVIDIA containers op een host met vGPU Manager ondersteunt. Zie [hoofdstuk 9](09-vgpu-en-mig-naast-elkaar.md#open-punten).
- **Niet geverifieerd:** welke Kubernetes-versie de metadata-bestanden nodig heeft met driver v0.5.1.
- **Niet uitgezocht:** de overige images van de `GPUCluster`-route en of de zelfstandige DRA-chart naast `ClusterPolicy` samengaat met vGPU-nodes.
- **Niet gevonden:** of containers en vGPU-VM's in Harvester één node of GPU kunnen delen, of MIG-slices voor containers werken op een node met het containerlabel, en in welk stadium de functie "bare-metal GPU workloads" van v1.9.0 zit. Zie [hoofdstuk 11](11-andere-routes-en-harvester.md#open-punten).
- **Niet gevonden:** of Harvester op een bestaand RKE2-cluster kan.
- **Niet gevonden:** of Open-IOV op Hopper (H100, H200) werkt, of een server met meerdere GPU's er één aan `vgsp.ko` kan geven terwijl de hostdriver de rest houdt, en of KubeVirt de mdev-types van `vgsp.ko` kan gebruiken. Zie [hoofdstuk 11](11-andere-routes-en-harvester.md#open-iov-v10x).
- **Tegenspraak:** nieuwsberichten en de README van Open-IOV zeggen dat het doorsturen van GPU-werk nog niet af is, de wiki zegt dat CUDA-uitvoering live is.
- **Niet onderzocht:** HAMi met dynamische MIG, de GPU Fractioning Operator in een proef, en containers in een Kubernetes-gastcluster op vGPU-VM's.
- **Niet gevonden:** een NVIDIA-bron die passthrough voor 3 GPU's en vGPU voor 1 GPU in één server als geheel beschrijft, of de vGPU Manager van de GPU Operator GPU's met rust laat die aan `vfio-pci` hangen, en of MIG in een passthrough-VM probleemloos opnieuw in te delen is. Zie [hoofdstuk 12](12-server-splitsen-met-kvm.md#open-punten).
- **Niet gevonden:** of NVIDIA vGPU for Compute op HGX H200 met KVM wordt ondersteund, en of shared NVSwitch en vGPU op één HGX-bord samen kunnen.
- **Tegenspraak, klein:** NVIDIA's pagina's zijn niet eenduidig over de release waarin vGPU for Compute voor HGX B300 op Linux KVM kwam (8.0 of 8.1).
- **Niet onderzocht:** de vGPU-VM's met libvirt beheren in plaats van met KubeVirt, en een KubeVirt-VM als Kubernetes-node van dezelfde host.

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
| 2026-12-14 | Gecontroleerd tegen NVIDIA's documentatie van release 8.4 (MIG-backed vGPU): geen verschil met release 9.1, bron B60 toegevoegd naast B29. Gewijzigd in hoofdstuk 5 en 6: P2P bij MIG-backed was "niet bevestigd" en is nu gedocumenteerd (B61 t/m B64); meerdere MIG-backed vGPU's per VM staan in de hypervisormatrix voor KVM (B63). Het advies is niet veranderd. |
| 2026-12-14 | Toegevoegd: kosten van vGPU op MIG-slices (hoofdstuk 8): lijstprijzen, telling, licentieserver, vragen voor de reseller. Bevindingen 30 t/m 33. Hoofdstuk 5 en 6 verwijzen ernaar. Het advies is niet veranderd. |
| 2026-12-14 | Toegevoegd: conclusie met alle mogelijkheden, redenen en referenties (hoofdstuk 10), bevinding 42. De conclusie van het onderzoek is niet veranderd; wel nieuw: de GPU-lijst van NVIDIA voor KubeVirt met vGPU noemt HGX H200 niet. |
| 2026-12-14 | Toegevoegd aan hoofdstuk 7: wat er gebeurt als een VM een MIG-slice via DRA vraagt (bevindingen 38 t/m 41, bron B72). De conclusie is niet veranderd. |
| 2026-12-14 | Toegevoegd: vGPU op MIG-slices naast alleen MIG op andere kaarten (hoofdstuk 9): het kan niet op één node, wel op twee soorten nodes. Bevindingen 34 t/m 37, twee voorbeelden, bronnen B70 en B71. Hoofdstuk 5 en 6 verwijzen ernaar. Het advies is niet veranderd. |
| 2026-12-11 | Toegevoegd: KubeVirt met DRA (hoofdstuk 7): werking, MIG, wat er anders wordt, opzet, voor- en nadelen, vijf voorbeelden. Hoofdstuk 1 verwijst nu naar hoofdstuk 7. Het advies is niet veranderd: voor VM's met een deel van een GPU blijft MIG-backed vGPU de route; DRA geeft een hele GPU per VM. |
| 2026-12-15 | Bron B43 vervangen door een vendor-neutrale bron (Intel) en B73 toegevoegd, in hoofdstuk 5 bij "Controleer of route A echt openstaat". De claim over AMD EPYC 9005 is vervallen: daarvoor is geen neutrale bron gevonden. De conclusie is niet veranderd. |
| 2026-12-15 | Toegevoegd: andere routes om een GPU te delen (HAMi, Open-IOV, NVIDIA's open-source vGPU-werk, GPU Fractioning Operator) en Harvester (hoofdstuk 11). Bevindingen 43 t/m 61, bronnen B74 t/m B99, B2 opnieuw gelezen. Open-IOV is later die dag bijgewerkt na het lezen van de projectsite en wiki: de eerste beschrijving (alleen initialisatie bevestigd, op nieuwsberichten gebaseerd) is vervangen door de stand van het project zelf, met de tegenspraak erbij, en de vraag "MIG-slices voor containers en KubeVirt-VM's op één node" is erbij beantwoord. De conclusie is niet veranderd: voor een VM met een deel van een GPU blijft NVIDIA vGPU de route, en containers en vGPU-VM's kunnen ook met Harvester alleen op aparte nodes. Hoofdstuk 10 verwijst ernaar. |
| 2026-12-16 | Toegevoegd: de server splitsen met KVM in een containernode en een vGPU-node (hoofdstuk 12). Bevindingen 62 t/m 76, bronnen B100 t/m B110; B11, B12, B15 en B18 opnieuw gelezen. Hoofdstuk 9 ("niet onderzocht" vervangen door een verwijzing, extra rij en regel in de keuzetabel) en hoofdstuk 10 (aanvulling en mogelijkheid 8) zijn aangepast. De conclusie is niet veranderd: gedocumenteerd lukt "één kaart vGPU en drie kaarten MIG" alleen met twee servers. Nieuw is een niet-gevalideerde route op één server met een VM-laag, waarbij alleen de containernode een VM kan zijn. |
