# 10. Conclusie: wat kan met GPU's voor VM's en containers, en wat niet

Markering: **G** = gedocumenteerd (documentatie of broncode), **A** = afgeleid (eigen conclusie), **Niet gevonden** = geen bron gevonden. `[Bn]` verwijst naar [bronnen.md](bronnen.md); onderaan staat een tabel met alle bronnen die hier worden gebruikt.

Toegevoegd op 2026-12-14. Vat hoofdstuk 1 t/m 9 samen. Dit hoofdstuk bevat geen nieuwe commando's. Het is bureauonderzoek: **niets is getest** op een cluster of op GPU-hardware.

Aanvulling van 2026-12-15: [hoofdstuk 11](11-andere-routes-en-harvester.md) bekijkt andere routes om een GPU te delen (HAMi, Open-IOV, NVIDIA's open-source vGPU-werk, GPU Fractioning Operator) en Harvester. Geen daarvan verandert de conclusie hieronder: voor een VM met een deel van een GPU blijft NVIDIA vGPU de route, en containers en vGPU-VM's kunnen ook met Harvester alleen op aparte nodes.

Aanvulling van 2026-12-16: [hoofdstuk 12](12-server-splitsen-met-kvm.md) onderzoekt of je één server met KVM in een containernode en een vGPU-node kunt splitsen. De conclusie hieronder blijft staan; nieuw is een niet-gevalideerde route op één server met een VM-laag (alleen met de vGPU Manager op de server en een VM met passthrough-GPU's als containernode; beide nodes als VM kan niet).

## Klopt de samenvatting?

De vraag was: klopt het dat alleen KubeVirt met vGPU op MIG-slices overblijft, dat daarvoor de hele node in vGPU-modus moet, en dat op die node geen containers met een MIG-slice kunnen draaien? **Ja, met twee kanttekeningen.**

| Stelling | Klopt? | Toelichting | Bron |
|---|---|---|---|
| Voor een VM met een deel van een GPU is vGPU de enige route | **Ja, maar er zijn twee soorten vGPU.** | MIG-backed vGPU (tot 7 VM's per H200, eigen rekeneenheden en geheugen) is de aanbevolen vorm. Time-sliced vGPU deelt een GPU ook (tot 32 VM's), maar zonder harde scheiding in rekentijd. **A** Passthrough en DRA geven een VM altijd een hele GPU. | B27, B29, B2, B54, B72 |
| De hele node moet in vGPU-modus | **Ja.** | Het type werk (containers, passthrough-VM's of vGPU-VM's) geldt per node, niet per kaart. Op de host komt de vGPU Manager in de plaats van de datacenter-driver. Het formaat (MIG-indeling en vGPU-type) kies je wel per GPU. | B11, B51, B41 |
| Op die node kunnen geen containers met een MIG-slice draaien | **Ja, en ook geen containers met een hele GPU.** | Een `vm-vgpu`-node krijgt geen datacenter-driver, container toolkit, device plugin of MIG Manager. Op een andere node in hetzelfde cluster kan het wel. Containers zonder GPU kunnen er waarschijnlijk wel draaien. **A** | B11, B51 |

"Voor nu" is een terecht voorbehoud: KubeVirt kan via DRA devices koppelen, maar de DRA-driver van NVIDIA biedt aan VM's alleen hele GPU's aan. In de code van de driver staat een opmerking dat MIG bij passthrough nog moet komen; een planning is niet gevonden. **G** [B52, B53]

## Conclusie in het kort

1. **Een VM met een deel van een GPU:** MIG-backed vGPU met KubeVirt en de device plugin, de hele node in `vm-vgpu`-modus. NVIDIA ondersteunt dit met KubeVirt op Ubuntu 22.04 met een kernel ouder dan 6.0, voor onder meer H200 NVL. **G** [B12, B11, B29]
2. **Containers met MIG-slices** draaien op een andere node. Eén kaart met vGPU's en drie kaarten met alleen MIG kan gedocumenteerd dus alleen met twee servers: één voor VM's en één voor containers. Op één server is een VM-laag een niet-gevalideerde uitweg (hoofdstuk 12). **G** [B11, B51] **A**
3. **DRA lost het niet op.** Met DRA krijgt een VM een hele GPU. Een MIG-slice of een vGPU naar een VM gaat niet via de NVIDIA-driver. **G** [B54, B52, B72]
4. **Licentie:** vGPU vraagt NVIDIA AI Enterprise per GPU en een eigen licentieserver. Bij H200 NVL zit de licentie voor 5 jaar in de prijs van de kaart. **G** [B34, B66, B67, B69]
5. **Eén server met vier kaarten:** je moet dan kiezen tussen alles VM's met vGPU, alles containers met MIG, of DRA met MIG voor containers en een hele GPU voor een VM (afgeleid uit de code, niet getest). **A** [B52, B54]

```mermaid
flowchart TD
    A["Wat heb je nodig?"] --> B{"VM's nodig?"}
    B -- nee --> C["Containers met MIG-slices: gewone containernode"]
    B -- ja --> D{"Een deel van een GPU per VM?"}
    D -- nee --> E["Passthrough: hele GPU per VM, node in vm-passthrough"]
    D -- ja --> F["MIG-backed vGPU: hele node in vm-vgpu"]
    F --> G{"Ook GPU-containers met MIG nodig?"}
    G -- ja --> H["Tweede node als containernode"]
    G -- nee --> I["Eén soort node is genoeg"]
```

## Wat kan

| # | Mogelijkheid | Wat je krijgt | Voorwaarden en nadelen | Bron |
|---|---|---|---|---|
| 1 | **MIG-backed vGPU in VM's** (KubeVirt, route A) | Tot 7 VM's per H200, in hardware gescheiden. Verschillende formaten per GPU kunnen naast elkaar; niet elke combinatie is geldig. | Hele node in `vm-vgpu`. AI Enterprise-licentie en een licentieserver. Ubuntu 22.04 met kernel < 6.0, SR-IOV in de BIOS, vGPU Manager-image zelf bouwen. Geen P2P over NVLink. Windows-VM's gebruiken op H200 geen MIG-backed type. | B27, B29, B60, B11, B12, B40, B41, B42, B61, B62 |
| 2 | **Time-sliced vGPU in VM's** | Tot 32 VM's per GPU; het geheugen is verdeeld, de rekentijd gaat om de beurt. **A** | Alleen voor licht werk. Niet op dezelfde GPU als MIG-backed. Dezelfde node- en licentievoorwaarden. P2P alleen met een vGPU van de hele GPU (H200-141C). | B27, B48, B49, B41, B61 |
| 3 | **Passthrough: een hele GPU per VM** (device plugin of DRA) | Volledige scheiding, geen licentie. | Node in `vm-passthrough`, dus ook geen GPU-containers. Geen live migratie. Wel een hele GPU per VM. DRA-passthrough in NVIDIA's driver is Alpha; KubeVirt's DRA-ondersteuning is Beta sinds v1.9. | B2, B11, B12, B54, B19, B3 |
| 4 | **Passthrough, MIG binnen de VM** | Eén VM met een hele GPU waarin meerdere gebruikers MIG-slices delen. | Gebruikers delen de kernel van die VM. Terugvaloptie als er geen licentie is. **A** (hoofdstuk 5) | |
| 5 | **Twee soorten nodes in één cluster** | Een vGPU-node voor VM's met MIG-backed vGPU en een containernode met MIG-slices, met één `ClusterPolicy`. | Minimaal twee servers. Een licentie hoort bij de server waarin de GPU's zitten. NVIDIA noemt passthrough-nodes en vGPU-nodes in één cluster mogelijk, mits de versies voor beide kloppen. | B11, B12, B51, B67 |
| 6 | **DRA op één server:** MIG-slices voor containers en een hele GPU voor een VM | Containers en VM's op dezelfde node, per GPU verdeeld. | Volgt uit de code, niet uit documentatie. Geen vGPU. `GPUCluster` in plaats van `ClusterPolicy`, beschreven voor een nieuwe installatie. Een race tussen een container-claim en een VM-claim op dezelfde GPU. **A** | B52, B54, B55, B51 |
| 7 | **Containers met MIG-slices, geen VM's** | Een deel van een GPU voor onderzoekers zonder vGPU-licentie. | Gebruikers delen de kernel van de node. Zie het onderzoek [onderzoekswerkplek](../2026-12-onderzoekswerkplek/README.md) en [GPU opsplitsen](../2026-12-gpu-opsplitsen/README.md). | |
| 8 | **Eén server splitsen met een VM-laag:** de server als vGPU-node, een VM met 3 GPU's in passthrough als containernode (MIG in de VM) | Twee nodes op één server: MIG-slices voor containers en MIG-backed vGPU voor VM's. Niet gevalideerd, niet getest. | Alleen de containernode kan een VM zijn; de vGPU-node niet (geen nested virtualization bij vGPU). Een GPU is vGPU of passthrough, niet beide. Gebrugde NVLink-kaarten naar dezelfde VM; HGX niet aan te raden. Zie [hoofdstuk 12](12-server-splitsen-met-kvm.md). **A** | B100, B101, B102, B103, B104, B105, B11 |

## Wat niet kan, en waarom

| # | Wat | Waarom het niet kan | Bron |
|---|---|---|---|
| 1 | **Containers (met MIG-slice of hele GPU) en VM's met vGPU op dezelfde node** | De GPU Operator kiest per node één type werk. De node krijgt de onderdelen die bij dat type horen; de operator haalt `gpu.deploy.*`-labels weg die er niet bij horen. Een `vm-vgpu`-node heeft geen datacenter-driver, container toolkit, device plugin of MIG Manager. NVIDIA schrijft dat een node geen combinatie van de typen draait. | B11, B51, B70 |
| 2 | **Eén kaart vGPU en drie kaarten alleen MIG op één node** | Gevolg van de vorige regel: het type geldt voor alle kaarten van de node. | B11, B51 |
| 3 | **Containers naast de vGPU Manager, buiten de operator om** | Een host heeft één NVIDIA-kerneldriver en de vGPU Manager vervangt de datacenter-driver. Dat NVIDIA containers op zo'n host ondersteunt, is niet gevonden. | B11 **Niet gevonden** |
| 4 | **Een MIG-slice als device in een VM, via passthrough of DRA** | KubeVirt heeft per device een PCI-adres of een mdev-UUID nodig. Een slice heeft geen van beide. De DRA-driver zet voor een slice geen VFIO klaar (`vfioEnabled` geldt alleen voor een GPU zonder slices) en geeft de slice het PCI-adres van de bovenliggende GPU. NVIDIA's procedure voor KubeVirt met DRA laat MIG buiten beschouwing, en KubeVirt's pagina noemt alleen hele GPU's. De verwachte uitkomst is een VM die niet start (niet getest). | B3, B6, B52, B53, B54, B72 |
| 5 | **vGPU via de DRA-driver van NVIDIA** | In de code van v0.5.1 en van `main` (14-12-2026) staat geen vGPU-, mdev- of SR-IOV-ondersteuning. NVIDIA's DRA-procedure verwijst voor vGPU naar de pagina zonder DRA. KubeVirt kan een mdev-device via DRA wel koppelen als de driver `mdevUUID` publiceert. | B52, B53, B54, B6 |
| 6 | **DRA (`GPUCluster`) en vGPU (`ClusterPolicy`) in één installatie van de operator** | De vGPU-onderdelen horen bij `ClusterPolicy`; `ClusterPolicy` en `GPUCluster` kunnen niet naast elkaar bestaan. **A** | B51, B54, B55 |
| 7 | **`DynamicMIG` naast VM-passthrough** | De driver weigert `DynamicMIG` samen met `PassthroughSupport` en start dan niet. | B52, B72 |
| 8 | **MIG-backed en time-sliced vGPU op dezelfde GPU** | Voor time-sliced moet MIG op die GPU uit; de vGPU Device Manager weigert de mix. NVIDIA schrijft het nergens uitdrukkelijk. | B48, B49, B41 |
| 9 | **Meerdere VM's op één MIG-slice (H200)** | NVIDIA noemt dit alleen voor RTX PRO-kaarten. | B28, B29, B50, B60 |
| 10 | **P2P over NVLink met MIG-backed vGPU's** | Alleen time-sliced vGPU's met de hele framebuffer doen P2P, ook bij NVSwitch. | B61, B62, B64 |
| 11 | **vGPU met de GPU Operator op Ubuntu 24.04 of nieuwer** | NVIDIA noemt KubeVirt met vGPU alleen met een kernel ouder dan 6.0. Op nieuwere OS-versies kan het met SR-IOV, maar buiten NVIDIA's ondersteuning, met één formaat per node. De enige uitzondering op de lijst is HGX GB200 NVL72 en GB300 NVL72 met Ubuntu 24.04. NVIDIA vGPU 20.0 ondersteunt Ubuntu 22.04 bovendien niet met een nieuwere HWE-kernel; nieuwe hardware heeft die vaak nodig. **A** | B12, B2, B39 |
| 12 | **vGPU zonder licentie** | Een VM werkt 20 minuten volledig en zakt daarna naar vrijwel geen rekenkracht. | B31 |
| 13 | **Een node zonder onderbreking tussen vGPU-modus en containermodus laten wisselen** | Omschakelen van het label stopt het GPU-werk en kan een herstart vragen; MIG-modus en slices overleven op H200 geen herstart. Niet aanbevolen. **A** | B38, B11 |

## Wat dit voor de wens betekent

De wens: één kaart met vGPU's op MIG-slices en drie kaarten met alleen MIG-slices, zonder vGPU.

- **Met twee servers** (een met 1 GPU, een met 3) werkt het: de ene wordt vGPU-node, de andere containernode. Opzet, configuratie en voorbeeldbestanden: [hoofdstuk 9](09-vgpu-en-mig-naast-elkaar.md). Niet getest.
- **Met één server met 4 kaarten** kies je één type voor de hele node (mogelijkheid 1, 2 of 7), of probeer je DRA met een hele GPU voor de VM (mogelijkheid 6, zonder vGPU), of een VM-laag met een containernode als VM (mogelijkheid 8, niet gevalideerd). Nummers verwijzen naar de tabel [Wat kan](#wat-kan).
- **Kosten:** geen aparte prijs voor vGPU op MIG-slices; de AI Enterprise-licentie per GPU. Zie [hoofdstuk 8](08-kosten-vgpu-op-mig.md).

## Wat nog open staat

- **Niet getest:** alles. Dit is bureauonderzoek op documentatie en broncode.
- **Niet gevonden:** of `sandboxWorkloads` achteraf aanzetten op een bestaand cluster wordt ondersteund. De huidige pagina zwijgt; de pagina van GPU Operator 1.11.0 (technische preview) zei dat het niet kon. [B11, B70]
- **Controleren:** NVIDIA's lijst voor KubeVirt met vGPU noemt H200 NVL en H100, en niet HGX H200 (lijst gelezen via een samenvatting van de ophaaltool). Vraag NVIDIA of de reseller of jullie type erbij hoort. [B12]
- **Tegenspraak in bronnen:** hoeveel licenties NVIDIA telt per GPU of per vGPU. Zie [hoofdstuk 6](06-vgpu-met-mig-combineren.md#licentie-de-telling-is-onduidelijk) en [hoofdstuk 8](08-kosten-vgpu-op-mig.md). [B32, B67]
- **Niet gevonden:** een planning van NVIDIA voor MIG of vGPU met DRA voor VM's, naast de opmerking in de code. [B52, B53]

## Referenties

| Nr | Bron | URL | Geraadpleegd | Waarvoor hier |
|---|---|---|---|---|
| B2 | KubeVirt user guide: host devices | https://github.com/kubevirt/user-guide/blob/main/docs/compute/host-devices.md | 2026-12-08 (commit van 07-12) | Passthrough met `permittedHostDevices`; SR-IOV-vGPU en één formaat per node bij route B |
| B3 | KubeVirt user guide: DRA GPU | https://github.com/kubevirt/user-guide/blob/main/docs/compute/dra_gpu.md | 2026-12-08; 2026-12-11 hele pagina gelezen (commit cb2fa90 van 07-12); 2026-12-14 de website-versie nogmaals (samenvatting door de ophaaltool): alleen hele GPU's met VFIO, geen MIG of vGPU genoemd | KubeVirt's DRA-pagina: alleen hele GPU's met VFIO, geen MIG of vGPU; status Beta sinds v1.9 |
| B6 | KubeVirt broncode, tag v1.10.0 | https://github.com/kubevirt/kubevirt/tree/v1.10.0 | 2026-12-08; 2026-12-11 (commit b0c8f3d); 2026-12-14 licentiebestand (Apache-2.0); `pkg/dra/utils.go` (PCI-adres of `mdevUUID`), `pkg/dra/admitter`, `hostdevice/dra` (`Managed: "no"`) opnieuw | KubeVirt v1.10.0: PCI-adres of `mdevUUID` uit de claim, geen controle op devicetype, `managed: no`; geen live migratie met passthrough |
| B11 | NVIDIA: GPU Operator with KubeVirt | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-kubevirt.html | 2026-12-08 (kopie van 20-10); 2026-12-14 opnieuw gelezen (commando's met v26.7.2) | Eén workloadtype per node, labels, vGPU Device Manager, SR-IOV in de BIOS |
| B12 | NVIDIA: GPU Operator platform support | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/platform-support.html | 2026-12-08 (kopie van 26-10) | Ondersteunde OS-versies, kernel < 6.0 en GPU's voor KubeVirt met vGPU; passthrough en vGPU in één cluster |
| B19 | NVIDIA DRA driver: KubeVirt VFIO-gids (ontwikkelbranch) | https://github.com/kubernetes-sigs/dra-driver-nvidia-gpu/blob/main/site/content/docs/guides/gpu-allocation/kubevirt-vfio-gpu-passthrough.md | 2026-12-08; 2026-12-11 (ook de pagina op dra-driver-nvidia-gpu.sigs.k8s.io, via zoekresultaat) | DRA-passthrough in NVIDIA's driver is Alpha |
| B27 | NVIDIA AI Enterprise 8.2: Hopper H200 vGPU-types | https://docs.nvidia.com/ai-enterprise/release-8/latest/infra-software/vgpu/reference/hopper-h200.html | 2026-12-08 (kopie van 24-10) | H200 vGPU-typen: MIG-backed (tot 7 per GPU) en time-sliced (tot 32 per GPU) |
| B28 | NVIDIA AI Enterprise 8: vGPU overview | https://docs.nvidia.com/ai-enterprise/release-8/latest/infra-software/vgpu/overview.html | 2026-12-08 (alleen fragment via zoekresultaat) | Meerdere VM's op één MIG-slice alleen voor RTX PRO |
| B29 | NVIDIA AI Enterprise 9: MIG-backed vGPU | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/features/mig-backed-vgpu.html | 2026-12-08 (alleen fragment via zoekresultaat); 2026-12-11 hele pagina gelezen; 2026-12-14 opnieuw gelezen (samenvatting door de ophaaltool, release 9.1, bijgewerkt 25-11-2026) | MIG-backed vGPU: eigen rekeneenheden en geheugen, gemengde formaten, beperkingen |
| B31 | NVIDIA AI Enterprise 8: licensing | https://docs.nvidia.com/ai-enterprise/release-8/latest/infra-software/vgpu/licensing.html | 2026-12-08 (kopie van 27-10) | Zonder licentie: 20 minuten volledig, daarna vrijwel geen rekenkracht |
| B32 | NVIDIA AI Enterprise 9: licensing | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/licensing.html | 2026-12-08 (alleen fragment via zoekresultaat); 2026-12-11 hele pagina gelezen; 2026-12-14 opnieuw gelezen (samenvatting door de ophaaltool, release 9.1, bijgewerkt 25-11-2026) | Licentietelling (per vGPU of 16 per GPU): tegenspraak |
| B34 | NVIDIA H200-productpagina; Lenovo Press H200 | https://www.nvidia.com/en-us/data-center/h200/ en https://lenovopress.lenovo.com/lp1944-nvidia-hgx-h200-141gb-gpu en https://www.nvidia.com/es-la/data-center/activate-license/ | 2026-12-08; 2026-12-14 aanvullend: NVIDIA-pagina's over H200 NVL (5 jaar inbegrepen) | H200 NVL: 5 jaar AI Enterprise inbegrepen, HGX H200 niet |
| B38 | NVIDIA MIG user guide: getting started | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/getting-started-with-mig.html | 2026-12-08 (kopie van 27-10) | MIG-modus en slices overleven op H200 geen herstart |
| B39 | NVIDIA vGPU 20.0 user guide: bekende beperkingen | https://docs.nvidia.com/vgpu/20.0/grid-vgpu-user-guide/ | 2026-12-08 (alleen fragment via zoekresultaat) | NVIDIA vGPU 20.0 ondersteunt Ubuntu 22.04 niet met een nieuwere HWE-kernel |
| B40 | NVIDIA gpu-driver-container, `vgpu-manager/` (commit 86e09d3) | https://github.com/NVIDIA/gpu-driver-container/tree/main/vgpu-manager | 2026-12-08 | Bouwinstructie voor het vGPU Manager-image |
| B41 | NVIDIA vGPU Device Manager, tag v0.5.2 | https://github.com/NVIDIA/vgpu-device-manager/tree/v0.5.2 | 2026-12-08; 2026-12-14 licentiebestand (Apache-2.0) en code voor GPU-selectie (`devices`, `device-filter`; een GPU die geen entry matcht blijft ongemoeid) | vGPU Device Manager: MIG en vGPU per GPU instellen, mix van MIG-backed en time-sliced wordt geweigerd |
| B42 | NVIDIA KubeVirt GPU device plugin, tag v1.6.1 | https://github.com/NVIDIA/kubevirt-gpu-device-plugin/tree/v1.6.1 | 2026-12-08; 2026-12-14 alleen het licentiebestand (BSD-achtig) | NVIDIA's device plugin: een resource per vGPU-type |
| B48 | NVIDIA AI Enterprise 9: host MIG provisioning | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/configuration/host-mig-provisioning.html | 2026-12-11 | MIG per GPU aan of uit; uit voor time-sliced |
| B49 | NVIDIA vGPU 21.0 user guide: installing and configuring the vGPU Manager | https://docs.nvidia.com/vgpu/21.0/grid-vgpu-user-guide/installing-configuring-grid-vgpu.html | 2026-12-11 (hele pagina, in drie delen) | Installatie van de vGPU Manager; MIG-backed en time-sliced niet gemengd |
| B50 | NVIDIA AI Enterprise 9: vGPU overview | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/overview.html | 2026-12-11 (deel van de pagina) | vGPU-overzicht release 9: meerdere VM's op één MIG-slice alleen RTX PRO |
| B51 | NVIDIA GPU Operator, tag v26.7.3 (commit dd9e434) | https://github.com/NVIDIA/gpu-operator/tree/v26.7.3 | 2026-12-11 (voor hoofdstuk 7 opnieuw: `GPUCluster`); 2026-12-14 licentiebestand (Apache-2.0); `state_manager.go` en `nodelabeling_controller.go` opnieuw (hoofdstuk 9) | GPU Operator v26.7.3: labelset per workloadtype, `ClusterPolicy` en `GPUCluster` |
| B52 | NVIDIA DRA driver, tag v0.5.1 (commit b04b415): documentatie, code en Helm-chart | https://github.com/kubernetes-sigs/dra-driver-nvidia-gpu/tree/v0.5.1 | 2026-12-11; 2026-12-14 `mig.go` (attributen van een slice) en `device_state.go` (opmerking over MIG bij passthrough) opnieuw | DRA-driver v0.5.1: MIG, VFIO, feature gates, MIG-slice krijgt geen VFIO, `DynamicMIG` en `PassthroughSupport` sluiten elkaar uit |
| B53 | NVIDIA DRA driver, ontwikkelbranch `main` (commit c03a487d van 07-12, v0.6.0-dev) | https://github.com/kubernetes-sigs/dra-driver-nvidia-gpu/tree/main | 2026-12-11 (alleen de verschillen met v0.5.1 gelezen); 2026-12-14 de stand van `main` (commit b5d9657 van 14-12) doorzocht op vGPU, mdev, SR-IOV en de opmerking over MIG bij passthrough | DRA-driver `main` (14-12-2026): nog geen vGPU-, mdev- of SR-IOV-code; opmerking over MIG bij passthrough |
| B54 | NVIDIA GPU Operator 26.7: GPU Operator with KubeVirt and DRA | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/26.7/gpu-operator-kubevirt-dra.html | 2026-12-11 (samenvatting door de ophaaltool, plus fragmenten uit zoekresultaten; niet de hele tekst zelf gelezen) | GPU Operator met KubeVirt en DRA: alleen hele GPU's, MIG buiten beschouwing, geen vGPU |
| B55 | NVIDIA GPU Operator: DRA Driver for NVIDIA GPUs (installatie) | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/dra-intro-install.html | 2026-12-11 (samenvatting door de ophaaltool; documenteert GPU Operator v26.7.3 en driver v0.5.1) | Installatie van de DRA-driver via de operator (`GPUCluster`, geen `ClusterPolicy` ernaast) |
| B60 | NVIDIA AI Enterprise 8.4: MIG-backed vGPU | https://docs.nvidia.com/ai-enterprise/release-8/latest/infra-software/vgpu/features/mig-backed-vgpu.html | 2026-12-14 (samenvatting door de ophaaltool; pagina laatst bijgewerkt 25-11-2026, release 8.4) | MIG-backed vGPU, release 8.4: zelfde als 9.1 |
| B61 | NVIDIA AI Enterprise 8.2: Peer-to-Peer CUDA Transfers | https://docs.nvidia.com/ai-enterprise/release-8/latest/infra-software/vgpu/features/p2p.html | 2026-12-14 (samenvatting door de ophaaltool van een opgeslagen kopie van 23-10-2026; release 8.2, bijgewerkt 02-09-2026, terwijl `latest` nu 8.4 is) | P2P: alleen time-sliced vGPU met de hele framebuffer (release 8.2) |
| B62 | NVIDIA AI Enterprise 9.1: Peer-to-Peer CUDA Transfers | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/features/p2p.html | 2026-12-14 (samenvatting door de ophaaltool; bijgewerkt 25-11-2026) | P2P: alleen time-sliced vGPU met de hele framebuffer (release 9.1) |
| B64 | NVIDIA AI Enterprise 9: NVSwitch | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/features/nvswitch.html | 2026-12-14 (alleen fragment via zoekresultaat) | NVSwitch: dezelfde P2P-beperking |
| B66 | NVIDIA Enterprise Licensing Guide: Pricing | https://docs.nvidia.com/ai-enterprise/planning-resource/licensing-guide/latest/pricing.html | 2026-12-14 (samenvatting door de ophaaltool van een opgeslagen kopie van 26-10-2026; pagina bijgewerkt 02-09-2026) | Lijstprijzen AI Enterprise |
| B67 | NVIDIA Enterprise Licensing Guide: NVIDIA AI Enterprise Licensing | https://docs.nvidia.com/ai-enterprise/planning-resource/licensing-guide/latest/licensing.html | 2026-12-14 (samenvatting door de ophaaltool; zonder versie of datum) | Licentie per GPU, gebonden aan de server |
| B69 | NVIDIA Delegated License Service 4.0.0: user guide | https://docs.nvidia.com/license-system/dls/4.0.0/nvidia-dls-user-guide/index.html | 2026-12-14 (alleen de eerste 100.000 van 701.685 tekens, via de ophaaltool; gepubliceerd 19-10-2026) | Licentieserver (DLS 4.0.0): vormen, minimale VM, offline gebruik |
| B70 | NVIDIA GPU Operator 1.11.0: Running KubeVirt VMs with the GPU Operator | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/1.11.0/gpu-operator-kubevirt.html | 2026-12-14 (alleen fragment via zoekresultaat; oude versie, technische preview) | GPU Operator 1.11.0 (oude technische preview): geen combinatie van workloadtypen; achteraf aanzetten niet ondersteund |
| B72 | NVIDIA DRA driver (documentatie): MIG-devices toewijzen | https://dra-driver-nvidia-gpu.sigs.k8s.io/docs/guides/gpu-allocation/mig/ | 2026-12-14 (samenvatting door de ophaaltool van een opgeslagen kopie; pagina voor driver v0.5.1, laatst gewijzigd 29-06-2026) | MIG-gids van de DRA-driver: slices voor containers, `DynamicMIG` en `PassthroughSupport` sluiten elkaar uit |
| B100 | NVIDIA MIG user guide: Supported Configurations | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/supported-configurations.html | 2026-12-15 (zoekresultaat); 2026-12-16 (samenvatting door de ophaaltool van een opgeslagen kopie van 27-10-2026) | Drie ondersteunde configuraties: bare metal (met containers en Kubernetes), GPU passthrough naar Linux-gasten op ondersteunde hypervisors, vGPU; de pagina noemt geen hypervisors |
| B101 | NVIDIA MIG user guide (release 620): Virtualization | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/620/virtualization.html | 2026-12-15 (zoekresultaat); 2026-12-16 (samenvatting door de ophaaltool) | In een Linux-gast met passthrough gelden dezelfde werkwijze, tools en MIG-profielen als op bare metal; de pagina zegt niets over waar MIG-modus aan moet, GPU-reset of beperkingen |
| B102 | NVIDIA vGPU user guide (latest): Using GPU Pass-Through | https://docs.nvidia.com/vgpu/latest/grid-vgpu-user-guide/using-gpu-pass-through.html | 2026-12-15 (samenvatting door de ophaaltool van een opgeslagen kopie van 21-10-2026; versie van "latest" niet vastgesteld) | Beperkingen van passthrough naast vGPU; stappen om op KVM een GPU van de nvidia-module naar vfio-pci te zetten en met `virsh` aan een VM te geven |
| B103 | NVIDIA vGPU user guide 20.0: Using GPU Pass-Through | https://docs.nvidia.com/vgpu/20.0/grid-vgpu-user-guide/using-gpu-pass-through.html | 2026-12-15 (alleen fragment via zoekresultaat) | De zin dat passthrough naast NVIDIA vGPU in één serverplatform kan, met beperkingen |
| B104 | NVIDIA vGPU release notes voor generic Linux KVM (latest): Known Product Limitations | https://docs.nvidia.com/vgpu/latest/grid-vgpu-release-notes-generic-linux-kvm/known-product-limitations.html | 2026-12-15 (samenvatting door de ophaaltool; fragmenten van de pagina's voor release 20.0 en 21.0 uit zoekresultaten) | Nested virtualization wordt in het algemeen niet ondersteund bij vGPU; geen uitzonderingen genoemd; geen vermelding van passthrough-GPU's met nested virtualization |
| B105 | NVIDIA vGPU R595 release notes voor Ubuntu: Known Product Limitations | https://docs.nvidia.com/vgpu/latest/grid-vgpu-release-notes-ubuntu/known-product-limitations.html | 2026-12-16 (samenvatting door de ophaaltool van een opgeslagen kopie van 11-10-2026) | Dezelfde uitspraak over nested virtualization voor het Ubuntu-platform; voorbeelden zijn Hyper-V in een Windows-gast |

Alle bronnen met de volledige aantekeningen staan in [bronnen.md](bronnen.md). Staat bij een bron "samenvatting door de ophaaltool" of "alleen fragment", dan is niet de hele pagina zelf gelezen.
