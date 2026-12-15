# 11. Andere routes om een GPU met KubeVirt te delen, en Harvester

Markering: **G** = gedocumenteerd (documentatie, broncode of nieuwsbericht), **A** = afgeleid (eigen conclusie), **Niet gevonden** = geen bron gevonden. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

Toegevoegd op 2026-12-15. Bouwt voort op [hoofdstuk 5](05-gpu-delen-mig-vgpu.md) (vGPU), [hoofdstuk 7](07-dra-met-kubevirt.md) (DRA), [hoofdstuk 9](09-vgpu-en-mig-naast-elkaar.md) (één type per node) en [hoofdstuk 10](10-conclusie.md) (conclusie).

Twee vragen: (1) werkt KubeVirt ook met een andere manier om een GPU te delen dan NVIDIA vGPU via de GPU Operator, bijvoorbeeld met HAMi? (2) biedt Harvester een oplossing om containers en KubeVirt-VM's op dezelfde node te draaien?

Dit hoofdstuk bevat geen commando's of configuratie om uit te voeren. Het is bureauonderzoek op documentatie, broncode en nieuwsberichten; **niets is getest** op een cluster of op GPU-hardware.

## Antwoord

**Voor een VM met een deel van een GPU blijft NVIDIA vGPU de enige route die ik gedocumenteerd en bruikbaar vond.** Geen van de andere routes naast NVIDIA vGPU geeft een VM een deel van een GPU in een vorm die je nu kunt inzetten; Harvester gebruikt zelf ook NVIDIA vGPU. **A** Het advies uit [hoofdstuk 10](10-conclusie.md) verandert niet.

**Harvester lost "containers met een GPU en vGPU-VM's op dezelfde node" niet op.** Harvester v1.9.0 kan containers met GPU en vGPU-VM's in hetzelfde cluster draaien, maar dan per node: een label wijdt een node aan containers, de andere nodes blijven voor VM's. **G** [B83, B84] Dat is dezelfde beperking als bij KubeVirt met de GPU Operator, met een label en een handleiding erbij. **A** [B11, B83]

| Route | Wat het is | VM met een deel van een GPU? | Containers en VM's op één node? | Stand | Bron |
|---|---|---|---|---|---|
| KubeVirt zelf | VM-laag | Alleen passthrough (hele GPU), mediated devices of SR-IOV vGPU | Niet beschreven | Gedocumenteerd | B2 |
| HAMi v2.11.1 | GPU-delen voor pods, met een hook in de container | **Nee**, alleen containers | Niet van toepassing | CNCF Incubating | B74 |
| Open-IOV 1.0 (pre-release) | Open-source vGPU door de GPU-firmwarelaag (GSP) te emuleren | In opzet ja; werkend niet | Niet genoemd | Homelab-fase, werk niet af | B75, B76, B77 |
| NVIDIA open-source vGPU-manager voor Nova | Kerneldriver in ontwikkeling | In opzet ja | Niet genoemd | Patchreeks, nog niet af | B78, B79, B80 |
| GPU Fractioning Operator | Geheugenlimiet per container naast de GPU Operator | **Nee**, alleen containers beschreven | Niet van toepassing | Nieuw; versie en stadium niet genoemd | B81 |
| Harvester v1.9.0 | Eigen platform met KubeVirt | **Ja**, MIG-backed vGPU sinds v1.7.0 | **Nee**, per node | Release 1.9.0; stadium niet genoemd | B82 t/m B89 |

## KubeVirt zelf

KubeVirt geeft een GPU op drie manieren aan een VM: PCI passthrough met `vfio-pci`, mediated devices (vGPU's) en SR-IOV vGPU's, die KubeVirt niet zelf aanmaakt maar via de generieke PCI-device plugin doorgeeft. De pagina beschrijft geen manier om één GPU zonder vGPU of mediated devices over meerdere VM's te verdelen, en zegt niets over tegelijk delen door containers en VM's. **G** [B2] Dat past bij wat [hoofdstuk 1](01-gpu-opties.md) en [hoofdstuk 7](07-dra-met-kubevirt.md) vonden.

## HAMi (v2.11.1)

- **Wat het doet:** HAMi deelt GPU's over Kubernetes-workloads door per pod geheugen en rekentijd te begrenzen en pods device-bewust te plannen. Het project noemt zichzelf CNCF Incubating. **G** [B74]
- **Hoe:** de device plugin van HAMi hangt een bibliotheek (`libvgpu.so`) en een bestand `/etc/ld.so.preload` in de container, zodat de begrenzing in het proces zelf zit. **G** [B74] (code: `server.go` van de NVIDIA-device-plugin en `docker/vgpu-init.sh`)
- **Geen harde grens:** het beveiligingsdocument van het project zegt dat deze begrenzing geen harde beveiligingsgrens is tegen een workload met genoeg rechten om de hook te omzeilen, bijvoorbeeld door `LD_PRELOAD` leeg te maken, een statisch binary te gebruiken of `ptrace` te gebruiken. **G** [B74] Voor onderzoekers met root in hun container is dat relevant. **A**
- **KubeVirt:** in de code en documentatie van v2.11.1 staat geen vermelding van KubeVirt, virtuele machines of libvirt. **G** [B74] (gezocht op die woorden; niets gevonden)
- **Conclusie:** een VM heeft een eigen kernel en eigen driver, en de hook van HAMi zit in de userspace van een container. HAMi kan dus geen deel van een GPU aan een VM geven. **A** Wel is het een mogelijke route voor **containers** met een deel van een GPU, naast of in plaats van MIG. Of het bij H200 met MIG samengaat, is niet onderzocht: de HAMi-documentatie verwijst naar een pagina over dynamische MIG die ik niet heb gelezen. **Niet onderzocht**

## Open-IOV (1.0 pre-release)

- **Wat het is:** een open-source project dat een NVIDIA-GPU over VM's wil verdelen met de ongewijzigde NVIDIA-driver in de VM. De kern is een kernelmodule (`vgsp.ko`) die de GPU-firmwarelaag (GSP) aan de hostkant nabootst; het is zonder NVIDIA vGPU-licentie bedoeld. De gebruikerscode heeft een BSD-3-licentie, de kernelmodules GPL-2.0. **G** [B75, B76, B77] (alleen via nieuwsberichten en een forumbericht van de auteur; de README van het project zelf is niet gelezen)
- **Stand:** het project is op 6 december 2026 aangekondigd en de pre-release is op 9 december 2026 gemeld. Volgens de berichten is er één GPU getest, een Turing TU104 (de chip van de RTX 2080), waarop alleen de initialisatie werkt en een standaard Linux-gastdriver laadt. Het doorsturen van GPU-werk, de stap die CUDA-kernels in de VM echt op de hardware draait, is nog niet af. Het bericht noemt het een homelab-project. **G** [B76]
- **Kubernetes en KubeVirt:** niet genoemd; als doel-hypervisors staan KVM, Xen, OpenXT en Qubes OS in het bericht. **G** [B76]
- **H200, ondersteuning en licentie:** niet gevonden of Hopper werkt, of NVIDIA ondersteuning geeft bij gebruik, en wat het voor de NVIDIA-licentievoorwaarden betekent. **Niet gevonden**
- **Conclusie:** niet geschikt voor een productieomgeving met onderzoekers. **A**

## NVIDIA's open-source vGPU-werk voor Nova

- NVIDIA bouwt een eigen vGPU-manager voor de open-source kerneldriver Nova (Rust, in de Linux-kernel). Er kwam een patchreeks van 13 patches op 5 september 2026, en op 14 september 2026 een v2-posting van 32 patches die de manager voor het aanmaken van vGPU-instances bevat; het VFIO-deel is daarin apart gezet. Of de tweede posting de eerste opvolgt, staat niet in de fragmenten die ik las. **G** [B78, B79]
- Op het KVM Forum 2026 liet NVIDIA zien dat het een lopende inspanning is; meer wordt verwacht voor Linux 7.5. **G** [B80]
- Dit gaat over NVIDIA's eigen vGPU-pad; of hiervoor nog een AI Enterprise-licentie nodig is, is niet gevonden. **Niet gevonden**
- **Conclusie:** het kan op termijn een andere kant van vGPU worden, maar is nu niet inzetbaar voor KubeVirt. **A**

## GPU Fractioning Operator

- Een nieuwe open-source operator die naast de NVIDIA GPU Operator draait. Hij zet MPS op elke GPU-node op, past per workload de geheugenlimiet en de rekenmodus toe en meet gebruik per GPU-deel. De geheugengrens komt van CUDA 13.4. **G** [B81]
- Hij werkt met pod-annotaties en met elke scheduler die die annotaties kan schrijven; KAI Scheduler v0.18.0 is de eerste geïntegreerde scheduler. **G** [B81]
- VM's worden niet genoemd, en de pagina geeft geen versie van de operator en zegt niet of hij productierijp is. **G** [B81]
- **Conclusie:** een extra manier om **containers** een deel van een GPU te geven, zonder hardware-isolatie zoals bij MIG. Niet voor VM's. **A**

## Harvester (SUSE Virtualization)

Harvester is een platform voor VM's dat op Kubernetes (RKE2) draait; SUSE levert het als SUSE Virtualization. De GPU-ondersteuning is gebouwd met KubeVirt en het device-plugin-systeem van Kubernetes. **G** [B83, B87, B88] Dit hoofdstuk bekijkt alleen wat het voor GPU's biedt.

**vGPU voor VM's.**

- vGPU kwam in v1.3.x en MIG-backed vGPU's in v1.7.x. **G** [B88] SUSE noemt MIG-backed vGPU in v1.7.1 een volledig ondersteunde functie. **G** [B89]
- Voorwaarden volgens de documentatie van v1.9: een GPU met SR-IOV, de add-on `nvidia-driver-toolkit` en de add-on `pcidevices-controller`. MIG-backed vGPU's bestaan alleen voor MIG-geschikte GPU's zoals A100, H100 en H200; elke MIG-backed vGPU krijgt de rekeneenheden van zijn GPU-instance voor zich alleen. **G** [B82]
- De pagina zegt niets over licenties en niets over of containers dezelfde GPU of node kunnen gebruiken. **G** [B82]

**Containers met een GPU (nieuw in v1.9.0).**

- Sinds Harvester v1.9.0 kunnen containers met een fysieke GPU draaien naast VM's met vGPU in hetzelfde cluster. Dat vraagt een externe Rancher-instantie (de ingebouwde is niet voor productie), of de experimentele add-on `rancher-k3k`, en de Rancher-functievlag `harvester-baremetal-container-workload`, die vanaf Rancher v2.15 GA is. **G** [B83]
- Harvester gebruikt hiervoor de NVIDIA GPU Operator: in het voorbeeld chart `v26.3.2`, met voorgecompileerde drivers van versie 595. **G** [B83] (De rest van dit onderzoek gebruikt v26.7.3.)
- Het label `harvesterhci.io/gpu-baremetal-workloads: "true"` op een node haalt de SR-IOV-GPU's van die node uit het beheer van Harvester, voorkomt dat `nvidia-driver-toolkit`-pods er starten en laat de GPU Operator de GPU's overnemen. De documentatie zegt dat je bij meerdere GPU-nodes bepaalde nodes uitsluitend aan deze containers kunt wijden. **G** [B83]
- De release notes van v1.9.0 zeggen dat de operator zich alleen op de aangewezen nodes richt en dat de overige nodes beschikbaar blijven voor VM's met vGPU. **G** [B84]
- In het voorbeeld heeft een cluster van twee nodes drie GPU's: de ene node (twee GPU's) krijgt `nvidia.com/gpu.deploy.operands=false` zodat de GPU Operator hem overslaat en hij voor vGPU-VM's blijft, de andere (één GPU) krijgt het containerlabel. De test in het bijbehorende issue (#5321) doet hetzelfde met twee nodes. **G** [B83, B85]

```mermaid
flowchart TD
    C["Harvester-cluster (v1.9.0)"] --> A["Node A: label gpu-baremetal-workloads=true"]
    C --> B["Node B: geen label, operands uit"]
    A --> A1["GPU Operator: driver, toolkit, device plugin"]
    A1 --> A2["Containers met GPU"]
    B --> B1["Harvester: SR-IOV-GPU en vGPU-beheer"]
    B1 --> B2["VM's met vGPU, ook MIG-backed"]
```

**Wat niet is gevonden.**

- **Eén node voor beide:** de pagina zegt niet uitdrukkelijk of containers en vGPU-VM's een node of GPU kunnen delen. **Niet gevonden** Alles in de voorbeelden en de release notes is per node. Dat een mix per GPU op één node niet kan, is mijn conclusie uit het label (dat per node geldt) en uit NVIDIA's regel dat een node één type GPU-werk draait. **A** [B83, B84, B11]
- **MIG voor containers:** de pagina over bare-metal workloads, de release notes en het issue noemen MIG niet voor containers. **Niet gevonden** MIG-slices voor containers naast MIG-backed vGPU is dus niet gedocumenteerd en niet getest. **A**
- **Stadium:** de release notes van v1.9.0 geven de functie geen GA-, experimenteel- of tech-preview-label. Het issue (#5321) is naar mijlpaal 1.10.0 verschoven omdat de aanpak nog werd onderzocht, terwijl de test op v1.9.0-rc5 slaagde; hoe dat samengaat, staat er niet. Behandel de functie als jong. **G**, **A** [B84, B85] (de gelezen kopieën van deze pagina's dateren van september tot december 2026)
- **Licentie:** de Harvester-pagina's die ik las zeggen er niets over. Voor vGPU geldt NVIDIA's regel: AI Enterprise-licentie per GPU en een licentieserver, zie [hoofdstuk 8](08-kosten-vgpu-op-mig.md). **G** [B82, B66, B67]
- **Bestaand cluster:** Harvester wordt als eigen besturingssysteem op bare metal geïnstalleerd (ISO, USB, PXE). De installatiepagina noemt installeren op een bestaand Kubernetes- of RKE2-cluster niet; ze noemt ook een optie "Harvester Binaries Only" zonder die te beschrijven. **G**, **Niet gevonden** [B86] Dezelfde pagina (versie 1.8) noemt drie nodes voor hoge beschikbaarheid, UEFI voor nieuwe installaties vanaf v1.8.0 en minimaal 16 CPU-kernen per node voor productie. **G** [B86]

## Wat dit betekent

| Situatie | Wat Harvester verandert | Bron |
|---|---|---|
| **Eén server met 4 GPU's** (één node) | Niets: de node is containernode (label) of vGPU-node. Hetzelfde als met KubeVirt en de GPU Operator. | A [B11, B83] |
| **Twee of meer GPU-servers** | Een node per soort, met label. Kan ook met RKE2, KubeVirt en `nvidia.com/gpu.workload.config` ([hoofdstuk 9](09-vgpu-en-mig-naast-elkaar.md)); Harvester pakt het in als platform. | A [B11, B83] |
| **Platform vervangen** | Harvester vervangt het besturingssysteem en de levenscyclus van de nodes. Voor containers is een externe Rancher nodig. Alleen de moeite waard als jullie toch een VM-platform zoeken. | A [B83, B86] |

## Een optie die ik alleen noem: containers in een gastcluster

[Hoofdstuk 9](09-vgpu-en-mig-naast-elkaar.md#opties-op-één-server) liet "de server in twee worker-VM's splitsen" onderzocht open. Een andere uitwerking is: de host (bijvoorbeeld met Harvester) deelt de GPU's met MIG-backed vGPU's aan VM's, en in die VM's draait een Kubernetes-gastcluster waarin containers de vGPU gebruiken. Fragmenten wijzen erop dat dit voorkomt: Harvester kan RKE2-gastclusters op zijn VM's maken, een bug in v1.9.0 noemt een vGPU op een RKE2-VM die Rancher maakte, en NVIDIA's ondersteuningsmatrix voor AI Enterprise 7.3 noemt RKE2 als Kubernetes met vGPU-gasten. **G** [B84, B89, B90] (alleen fragmenten gelezen)

Gevolgen volgens mij: containers krijgen dan een vGPU in plaats van een hardware-MIG-slice rechtstreeks, de licentie geldt per vGPU in de gast, en je hebt twee lagen Kubernetes. **A** Niet verder onderzocht en niet getest.

## Open punten

- **Niet gevonden:** of containers en vGPU-VM's op één node of één GPU samen kunnen in Harvester. Vraag het aan SUSE.
- **Niet gevonden:** of MIG-slices voor containers werken op een node met het label `harvesterhci.io/gpu-baremetal-workloads`, en of dezelfde node MIG-backed vGPU's voor VM's kan houden.
- **Niet gevonden:** het stadium van de functie "bare-metal GPU workloads" in v1.9.0, en het effect van de mijlpaal 1.10.0 van het issue.
- **Niet gevonden:** of Harvester op een bestaand RKE2-cluster kan.
- **Niet gevonden:** wat Open-IOV doet op Hopper-GPU's, en wat NVIDIA ervan vindt.
- **Niet gevonden:** of NVIDIA's vGPU-manager voor Nova een licentie vraagt.
- **Niet onderzocht:** HAMi met dynamische MIG; de GPU Fractioning Operator in een proef; containers in een gastcluster.
- **Tegenspraak, klein:** de documentatie van v1.9 noemt de functievlag GA vanaf Rancher v2.15.x, een andere pagina vanaf v2.15.0. [B83]
- **Niet getest:** alles in dit hoofdstuk.
