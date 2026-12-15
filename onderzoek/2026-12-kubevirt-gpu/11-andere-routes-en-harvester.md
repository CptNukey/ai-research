# 11. Andere routes om een GPU met KubeVirt te delen, en Harvester

Markering: **G** = gedocumenteerd (documentatie, broncode of nieuwsbericht), **A** = afgeleid (eigen conclusie), **Niet gevonden** = geen bron gevonden. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

Toegevoegd op 2026-12-15. Bouwt voort op [hoofdstuk 5](05-gpu-delen-mig-vgpu.md) (vGPU), [hoofdstuk 7](07-dra-met-kubevirt.md) (DRA), [hoofdstuk 9](09-vgpu-en-mig-naast-elkaar.md) (één type per node) en [hoofdstuk 10](10-conclusie.md) (conclusie).

Twee vragen: (1) werkt KubeVirt ook met een andere manier om een GPU te delen dan NVIDIA vGPU via de GPU Operator, bijvoorbeeld met HAMi? (2) biedt Harvester een oplossing om containers en KubeVirt-VM's op dezelfde node te draaien?

Dit hoofdstuk bevat geen commando's of configuratie om uit te voeren. Het is bureauonderzoek op documentatie, broncode en nieuwsberichten; **niets is getest** op een cluster of op GPU-hardware.

## Antwoord

**Voor een VM met een deel van een GPU blijft NVIDIA vGPU de enige route die ik gedocumenteerd en bruikbaar vond.** Geen van de andere routes naast NVIDIA vGPU geeft een VM een deel van een GPU in een vorm die je nu kunt inzetten; Harvester gebruikt zelf ook NVIDIA vGPU. **A** Het advies uit [hoofdstuk 10](10-conclusie.md) verandert niet.

**Harvester lost "containers met een GPU en vGPU-VM's op dezelfde node" niet op.** Harvester v1.9.0 kan containers met GPU en vGPU-VM's in hetzelfde cluster draaien, maar dan per node: een label wijdt een node aan containers, de andere nodes blijven voor VM's. **G** [B83, B84] Dat is dezelfde beperking als bij KubeVirt met de GPU Operator, met een label en een handleiding erbij. **A** [B11, B83]

**Open-IOV maakt "MIG-slices voor containers én KubeVirt-VM's op één node" nu niet mogelijk.** Het project noemt Hopper alleen als doel, noemt MIG alleen als plan, claimt de GPU exclusief (de NVIDIA-hostdriver wordt losgekoppeld) en kent geen Kubernetes- of KubeVirt-integratie. **G** [B94, B96, B98] Een verdeling per GPU (één GPU voor VM's, de rest met MIG voor containers) is denkbaar, maar nergens beschreven of getest. **A** Zie de sectie over Open-IOV.

| Route | Wat het is | VM met een deel van een GPU? | Containers en VM's op één node? | Stand | Bron |
|---|---|---|---|---|---|
| KubeVirt zelf | VM-laag | Alleen passthrough (hele GPU), mediated devices of SR-IOV vGPU | Niet beschreven | Gedocumenteerd | B2 |
| HAMi v2.11.1 | GPU-delen voor pods, met een hook in de container | **Nee**, alleen containers | Niet van toepassing | CNCF Incubating | B74 |
| Open-IOV v1.0.x | Open-source vGPU door de GPU-firmwarelaag (GSP) te emuleren | In opzet ja; volgens het project werkend op Turing en Blackwell GB10, **niet op Hopper** (alleen doel) | **Nee op dezelfde GPU**: claimt de GPU exclusief; gemengd per GPU niet beschreven; MIG alleen als plan | Eigen opgave; isolatie en quota's niet af, audit open | B91 t/m B99 |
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

## Open-IOV (v1.0.x)

Bijgewerkt op 2026-12-15 na het lezen van de projectsite en de wiki zelf. De eerste versie van dit hoofdstuk berustte alleen op nieuwsberichten en is op één punt achterhaald (zie "Tegenspraak").

- **Wat het is:** een open-source project dat een NVIDIA-GPU over VM's wil verdelen met de ongewijzigde NVIDIA-driver in de VM, zonder vGPU-licentie en zonder drivers, firmware of hypervisors te patchen. De kern is de hostmodule `vgsp.ko`: die bootst de besturingslaag na (een virtueel PCIe-apparaat, geheugenvensters, interrupts en VFIO mediated devices) plus het opstarten en de besturing van de GSP-firmware, en stuurt het eigenlijke werk naar de fysieke GPU. De documentatie heeft een CC-BY-4.0-licentie, de gebruikerscode BSD-3-Clause en de kernelmodules GPL-2.0. **G** [B91, B92]
- **Versie:** de site meldt v1.0.0 van 2026-12-11, de wiki-index v1.0.2 van 2026-12-12, de statuspagina een momentopname van 2026-12-08 en de pagina over interfaces `v1.0.0-prerelease`. De versies verschillen per pagina; het project verandert snel. **G** [B91, B93, B95, B99] De auteur kondigde het project op 6 december 2026 aan en nieuwsberichten meldden de pre-release op 9 december 2026. **G** [B75, B76, B77]
- **Wat volgens het project werkt:** CUDA-uitvoering in een VM is "live" op een Turing TU104 (RTX 2080-klasse; standaard NVIDIA-driver 570.144, CUDA 12.8; 15 van 15 compute-tests, PyTorch en vLLM) en op een Blackwell GB10 (DGX Spark, aarch64; driver 580.196.07; PyTorch FP8, twee-node-test). Dit is de eigen opgave van het project; een onafhankelijke test heb ik niet gevonden. **G** [B94, B95]
- **Tegenspraak:** de nieuwsberichten van 9 december en de README (kopie van 8 december) zeggen dat het doorsturen van GPU-werk nog niet af is en dat alleen de initialisatie werkt. De wiki zegt dat CUDA-uitvoering live is. De wiki is specifieker en van dezelfde dagen; welke klopt, kan ik niet vaststellen. **G** [B76, B92, B95]
- **Welke GPU's:** *Reference* is x86_64 met Turing TU104, *Supported* is aarch64 met Blackwell GB10, en voor een RTX 3090 (Ampere) bestaat een fork van een gemeenschapslid. *Target* zijn Ampere en Ada (consumentenkaarten), **Hopper/datacenter** en GH200, GB200 en GB300; "target" betekent volgens het project "ontworpen, bring-up volgt". H100, H200 en A100 staan niet bij naam in de matrix. **G** [B94, B98] Een target zonder gemeten bring-up is volgens mijn lezing nog niet gevalideerd. **A**
- **MIG:** komt in de hele documentatie op één plek voor: de Hopper-doelregel noemt een profiel en een "MIG-bewust" planningsbeleid voor meerdere gebruikers. Het is dus een plan, geen functie. **G** [B94] De README, de documentatie-index, de FAQ, de doelenpagina en de statuspagina noemen MIG niet. **G** [B92, B93, B95, B97, B98]
- **Meerdere VM's per GPU:** meerdere mdev-apparaten kunnen naast elkaar bestaan en twee VM's tegelijk draaien is getest op de TU104. Harde VRAM-quota, eerlijke verdeling tussen VM's en 3D voor meerdere VM's staan als werk in uitvoering. Beveiligingshardening en een onafhankelijke audit zijn nog open; het project zegt dat die nodig zijn vóór gebruik met niet-vertrouwde gasten. **G** [B95, B97, B98]
- **Host en containers:** `vgsp.ko` claimt de GPU exclusief zolang de vGPU-service draait en de standaard `nvidia`-hostdriver wordt dan losgekoppeld; bij het uitladen van `vgsp.ko` komt die terug (229 ms op Turing, 11 ms op Blackwell). De pagina zegt niets over containers. **G** [B96] Dus kan een container die GPU in die periode niet gebruiken, en MIG-slices voor containers worden aangemaakt via de NVIDIA-hostdriver, niet via `vgsp.ko`. **A**
- **Meer GPU's in één server:** de pagina's beschrijven geen server met meerdere NVIDIA-GPU's. Of `vgsp.ko` één GPU kan claimen terwijl de hostdriver de overige GPU's blijft gebruiken, staat nergens. **Niet gevonden** Als dat per PCI-apparaat kan, is een verdeling per GPU denkbaar (bijvoorbeeld één GPU voor VM's, de rest met MIG voor containers), maar dat is nergens beschreven of getest. **A**
- **Kubernetes, KubeVirt, containers, device plugin:** niet genoemd op de hoofdpagina, in de README, de documentatie-index, de FAQ, de doelen- en de statuspagina. Hypervisors: KVM met QEMU is *Reference*, libvirt *Supported*, Cloud Hypervisor en crosvm *Experimental*, Xen en Qubes OS *Target*. **G** [B91, B92, B93, B94, B95, B97, B98] KubeVirt heeft een pad voor mediated devices [B2]; of dat werkt met de mdev-types van `vgsp.ko`, staat nergens en is niet getest. De NVIDIA GPU Operator beheert vGPU met NVIDIA's eigen vGPU-manager en kent `vgsp.ko` niet. Je zou het aanmaken van de mdev's (nu via een script), de KubeVirt-configuratie en de planning zelf moeten bouwen. **A**
- **Afhankelijk van interne NVIDIA-interfaces:** de wiki zegt dat de GSP-RM-aanroepen, opstartprocedures en geheugentabelcodering gedrag zijn dat op gedateerde builds is waargenomen en niet door NVIDIA wordt gegarandeerd voor latere drivers of chips. Gevalideerd zijn TU104 met driver 570.144 en GB10 met 580.178.04 en 580.196.07. Het project vangt verschillen host-side op met profielen per generatie en driver, en zegt niet uitdrukkelijk dat een nieuwe driver het stukmaakt. **G** [B99] Voor een platform dat NVIDIA-drivers en firmware bijwerkt, is dat een onderhoudsrisico. **A**
- **Ondersteuning en licentievoorwaarden:** de pagina's zeggen "zero licensing fees" en dat NVIDIA-drivers en firmware niet worden meegeleverd; ze zeggen niet dat NVIDIA het project ondersteunt of onderschrijft. **G** [B91, B97] Wat het gebruik voor de NVIDIA-voorwaarden betekent, is niet onderzocht. **Niet gevonden**
- **Conclusie voor "MIG-slices voor containers én KubeVirt-VM's op één node":** nu niet mogelijk met Open-IOV. Redenen: Hopper/H200 is een doel en geen werkende functie, MIG is alleen een plan, `vgsp.ko` claimt de GPU exclusief, er is geen Kubernetes- of KubeVirt-integratie, quota en isolatie zijn niet af en er is geen audit. **A** Wat het later wel kan opleveren is een verdeling per GPU (zie hierboven); volg daarvoor het Hopper-profiel, het MIG-bewuste planningsbeleid, hosts met meerdere GPU's en een KubeVirt-voorbeeld. **A**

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
- **Niet gevonden:** of Open-IOV op Hopper-GPU's (H100, H200) werkt, of een server met meerdere NVIDIA-GPU's één GPU aan `vgsp.ko` kan geven terwijl de hostdriver de rest houdt, of KubeVirt de mdev-types van `vgsp.ko` kan gebruiken, en wat NVIDIA ervan vindt.
- **Tegenspraak:** nieuwsberichten en de README van Open-IOV zeggen dat het doorsturen van GPU-werk nog niet af is, de wiki van het project zegt dat CUDA-uitvoering live is. [B76, B92, B95]
- **Niet gevonden:** of NVIDIA's vGPU-manager voor Nova een licentie vraagt.
- **Niet onderzocht:** HAMi met dynamische MIG; de GPU Fractioning Operator in een proef; containers in een gastcluster.
- **Tegenspraak, klein:** de documentatie van v1.9 noemt de functievlag GA vanaf Rancher v2.15.x, een andere pagina vanaf v2.15.0. [B83]
- **Niet getest:** alles in dit hoofdstuk.
