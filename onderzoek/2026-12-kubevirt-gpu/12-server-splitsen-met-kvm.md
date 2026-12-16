# 12. De server splitsen met KVM: een containernode en een vGPU-node

Markering: **G** = gedocumenteerd (documentatie of release notes), **A** = afgeleid (eigen conclusie), **Niet gevonden** = geen bron gevonden. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

Toegevoegd op 2026-12-16. Bouwt voort op [hoofdstuk 9](09-vgpu-en-mig-naast-elkaar.md#opties-op-één-server) (één type per node; "de server in twee worker-VM's splitsen" stond daar als niet onderzocht), [hoofdstuk 5](05-gpu-delen-mig-vgpu.md) (vGPU) en [hoofdstuk 10](10-conclusie.md) (conclusie).

Vraag: kun je op de server KVM installeren en daarmee twee nodes maken, één voor containers met MIG-slices op drie GPU's en één voor KubeVirt met vGPU's op één GPU? Kan dat met KVM?

Dit hoofdstuk bevat geen configuratie om uit te voeren. De stappen onder "Uitwerking 2: wat NVIDIA beschrijft" zijn een samenvatting in eigen woorden, geen kant-en-klaar script. Het is bureauonderzoek op documentatie; **niets is getest** op een cluster of op GPU-hardware. De NVIDIA-pagina's zijn gelezen via samenvattingen van de ophaaltool, een deel uit opgeslagen kopieën van oktober 2026 (zie de kolom "Geraadpleegd" in de bronnen). Controleer de details in de originele pagina voor je erop bouwt.

## Antwoord

**Ja, maar alleen als de server zelf de vGPU-node blijft en alleen de containernode een VM wordt. Beide nodes als VM kan niet.**

- **Containernode als VM, met 3 GPU's in passthrough en MIG in de VM:** de onderdelen zijn gedocumenteerd. NVIDIA noemt passthrough naar Linux-gasten als ondersteunde MIG-configuratie en zegt dat in zo'n gast dezelfde werkwijze en MIG-profielen gelden als op bare metal. De GPU Operator is gevalideerd voor VM's met passthrough. **G** [B100, B101, B12]
- **vGPU-node (KubeVirt) als VM:** valt buiten wat NVIDIA beschrijft. De GPU Operator-documentatie gaat ervan uit dat nodes die GPU-VM's draaien bare metal zijn, en NVIDIA vGPU ondersteunt in het algemeen geen nested virtualization, dus een hypervisor in een gast-VM. **G** [B11, B104, B105] KubeVirt in een VM start zelf weer VM's; dat is nested. **A**
- **Passthrough en vGPU in één server:** NVIDIA staat het toe, met beperkingen, onder andere dat een GPU het ene of het andere is. **G** [B103, B102, B15]
- **KVM zelf:** Ubuntu en RHEL (met KVM) staan als hypervisor in NVIDIA's ondersteuningsmatrix voor vGPU for Compute (release 8.2, alleen single-node). **G** [B108] KubeVirt draait zelf al op KVM, dus KVM installeren is geen nieuwe keuze maar de vraag wie de VM met de 3 GPU's beheert. **A**
- **Niet gevonden:** een NVIDIA-bron die precies deze indeling als geheel beschrijft of valideert. Een forumvraag met bijna dezelfde indeling (vier A100's: twee in passthrough, twee voor MIG/vGPU, op Ubuntu 22.04 met KVM) meldt dat de bindinstellingen niet werkten; het enige antwoord bevestigt niets en er staat geen oplossing. **G** [B110] Er is dus geen bewijs gevonden dat het werkt, en ook niet dat het niet werkt.
- **Het type H200 beslist.** Met H200 NVL (PCIe) is 3+1 mogelijk als de NVLink-bruggen het toelaten. Met een HGX-bord zou ik het niet proberen. Zie [Het type H200 beslist](#het-type-h200-beslist).

```mermaid
flowchart TB
    subgraph V1["Uitwerking 1: twee VM's op een KVM-host"]
        H1["KVM-host zonder Kubernetes"]
        H1 --> A1["VM-node A: 3 GPU's in passthrough, MIG voor containers"]
        H1 --> B1["VM-node B: KubeVirt met vGPU, niet ondersteund"]
    end
    subgraph V2["Uitwerking 2: de server blijft de vGPU-node"]
        H2["Server: vGPU Manager, KubeVirt, 1 GPU met MIG-backed vGPU"]
        H2 --> A2["VM-node A: 3 GPU's in passthrough, GPU Operator met MIG voor containers"]
    end
```

## De twee uitwerkingen naast elkaar

| | Containernode (3 GPU's, MIG) | vGPU-node (1 GPU, KubeVirt) | Oordeel |
|---|---|---|---|
| **1. Beide als VM op een KVM-host** | VM met passthrough, MIG in de VM | VM met KubeVirt en vGPU | **Valt af**: de vGPU-node zou nested virtualization of een vGPU Manager in een VM nodig hebben. **A** [B11, B104, B105] |
| **2. Server is de vGPU-node, containernode is een VM** | VM met 3 GPU's in passthrough | De fysieke server zelf, met vGPU Manager en KubeVirt | **Denkbaar, niet gevalideerd.** Alle onderdelen zijn gedocumenteerd, de combinatie niet. **A** |

Een derde uitwerking noem ik alleen: de host als pure KVM-host zonder Kubernetes, met vGPU-VM's die je met libvirt beheert in plaats van met KubeVirt. Dat is een heel ander platform (geen Kubernetes-integratie voor de VM's) en is niet onderzocht.

## Uitwerking 2: wat NVIDIA beschrijft

**Beperkingen van passthrough naast vGPU in één server.** **G** [B15, B102, B103]

1. Een GPU host vGPU's of is in passthrough, maar nooit allebei tegelijk.
2. Eén VM kan niet vGPU en passthrough tegelijk hebben.
3. Een GPU in passthrough is alleen vanuit de VM te monitoren, niet met `nvidia-smi` op de host.
4. In de BIOS moeten VT-d/IOMMU en SR-IOV aan staan.
5. GPU's die via NVLink met elkaar verbonden zijn, moeten in passthrough naar dezelfde VM.

Als alle GPU's van een server naar passthrough gaan, is de vGPU Manager niet nodig. **G** [B102] Dat geldt hier niet: één GPU blijft voor vGPU.

**Een GPU van vGPU naar passthrough zetten op KVM (bij geïnstalleerde vGPU Manager).** In mijn woorden, gelezen via een samenvatting; **niet getest**. **G** [B102]

1. Zorg dat geen VM of proces de GPU gebruikt. Bij GPU's met SR-IOV (zoals Ampere) schakel je eerst de virtuele functies van die GPU uit met het script `sriov-manage` in `/usr/lib/nvidia/`.
2. Controleer met `lspci -d 10de: -k` dat de GPU aan de module `nvidia` hangt.
3. Schrijf `1` naar `unbindLock` in de map van die GPU onder `/proc/driver/nvidia/gpus/` en controleer dat er `1` staat; bij `0` gebruikt nog iets de GPU.
4. Schrijf het PCI-adres naar `unbind` in `/sys/bus/pci/drivers/nvidia`.
5. Zet `driver_override` van de GPU (onder `/sys/bus/pci/devices/`) op `vfio-pci`, schrijf het adres naar `bind` in `/sys/bus/pci/drivers/vfio-pci` en maak `driver_override` weer leeg.
6. Geef de GPU in libvirt als `hostdev` (type `pci`, `managed="yes"`) aan de VM en installeer in de VM de NVIDIA-driver.

**Waarschuwing:** daarna is de GPU niet meer beschikbaar voor de host en voor vGPU-VM's. Stap 3 controleert dat niets de GPU gebruikt; sla die controle niet over. **Terugdraaien:** stop de VM, haal de GPU van `vfio-pci` los en bind hem terug aan `nvidia` (dezelfde stappen omgekeerd). NVIDIA beschrijft dit terugdraaien in de gelezen samenvatting niet; dit is mijn afleiding. **A**

**Geheugen.** NVIDIA's voorbeeld voor een passthrough-VM waarschuwt dat het toegewezen geheugen volledig wordt gereserveerd. **G** [B109] (alleen fragment gelezen)

## Uitwerking 2: wat ik daaruit afleid

- **Het "één type per node"-probleem verdwijnt.** De GPU Operator kiest per node één type GPU-werk, zonder combinatie. **G** [B11] De fysieke server zou het label `vm-vgpu` krijgen, de VM met 3 GPU's draait als eigen Kubernetes-node de GPU Operator in containermodus met MIG. Het zijn dan twee nodes, ook al is het één server. **A**
- **Wie beheert de VM?** Met libvirt naast Kubernetes, of als KubeVirt-VM op de host die zelf als node in het cluster komt. Niets in de bronnen beschrijft een van beide voor deze indeling. **A**
- **De binding moet bij elke herstart van de host terugkomen.** NVIDIA beschrijft de stappen voor een draaiende host; hoe je de drie GPU's bij het opstarten naar `vfio-pci` laat gaan terwijl de vierde bij de vGPU Manager blijft, staat in de gelezen pagina niet. De GPU's hebben hetzelfde apparaat-ID, dus een lijst van apparaat-ID's in de kernelparameters is te grof; een instelling per PCI-adres is nodig. **A**
- **Wat de vGPU Manager van de GPU Operator met de drie vfio-GPU's doet, is onbekend.** De operator kent per node één type en regelt de host niet voor deze mix. Valt de operator hier af, dan installeer je de vGPU Manager zelf; dat valt buiten NVIDIA's operator-ondersteuning ([hoofdstuk 9](09-vgpu-en-mig-naast-elkaar.md#opties-op-één-server), "Zelf de host inrichten"). **A**
- **De VM krijgt het grootste deel van de CPU en het RAM** van de server, omdat het geheugen vastgezet wordt. **A** [B109]
- **Herindelen kost een VM-stop.** Van 3+1 naar 2+2 vraagt: VM stoppen, binding wijzigen, VM aanpassen. **A**
- **Monitoring van de 3 GPU's loopt via de VM,** niet via de host. **G** [B102]

## Het type H200 beslist

| Type | Wat het voor 3+1 betekent |
|---|---|
| **H200 NVL (PCIe-kaarten)** | Elke kaart is los in passthrough te geven. Zitten de kaarten in NVLink-bruggen, dan moeten gebrugde kaarten in passthrough naar dezelfde VM. **G** [B15, B102] Bij bruggen in paren snijdt een 3+1-verdeling een brug door; 2+2 niet. **A** Zonder bruggen is er geen bezwaar. **Niet gevonden:** of een gebrugde kaart vGPU's mag draaien terwijl zijn partner in passthrough staat ([README](README.md#risicos-en-open-punten)). NVIDIA's lijst voor KubeVirt met vGPU noemt H200 NVL ([hoofdstuk 10](10-conclusie.md#wat-nog-open-staat)). |
| **HGX H200 (SXM met NVSwitch)** | Veel lastiger. Fabric Manager kent drie modellen: volledige passthrough (1, 2, 4, 8 of 16 GPU's), shared NVSwitch (1, 2, 4 en 8 GPU's) en vGPU. De standaardpartities voor HGX zijn 8, 4, 2 en 1 GPU's en H200 gebruikt dezelfde standaard; een partitie van 3 GPU's staat niet in de standaardtabellen, maar de pagina noemt hem ook niet ongeldig. Of eigen partities kunnen, heb ik niet gelezen. **G** [B18] Bij shared NVSwitch hoort een aparte service-VM voor de NVSwitches. **G** [B18] Staan alle GPU's van het bord in één VM, dan gaan de NVSwitches mee en draait Fabric Manager in die VM. **G** [B109] **Niet gevonden:** of shared-NVSwitch-passthrough en vGPU op hetzelfde bord samen kunnen; de gelezen delen zeggen het niet. [B18] Voor KVM met vGPU zegt release 7.8 van de ondersteuningsmatrix dat HGX met KVM niet wordt ondersteund voor vGPU for Compute. **G** [B106] Later is HGX B300 op Linux KVM toegevoegd (met release 8.0 of 8.1; de bronnen zijn hier niet eenduidig). **G** [B107] Voor HGX H200 staat in release 8.2 het platform in de matrix, zonder hypervisor erbij. **G** [B108] Een bord is dus niet te verdelen in 3 GPU's en 1 vGPU-GPU met wat ik vond. **A** |

## Wat je inlevert (afgeleid)

| Wat | Gevolg | |
|---|---|---|
| Een extra laag | Hypervisor en Kubernetes beheren; een bijkomende node in het cluster | **A** |
| Vaste verdeling | Een andere verdeling vraagt een VM-stop en nieuwe binding | **A** |
| CPU en RAM | De VM krijgt gereserveerd geheugen; wat je de VM geeft, is niet beschikbaar voor de host en KubeVirt-VM's | **A** [B109] |
| Monitoring | De 3 GPU's zijn op de host niet te zien | **G** [B102] |
| Ondersteuning | Geen NVIDIA-bron voor de combinatie als geheel; bij problemen kan de ondersteuning wijzen naar een niet-gevalideerde opzet | **A** |
| Licentie | Niet opnieuw onderzocht, zie [hoofdstuk 8](08-kosten-vgpu-op-mig.md). **Niet gevonden:** of NVIDIA bij vGPU op één GPU ook licenties verwacht voor de passthrough-GPU's van dezelfde server | |

## Wat je in een proef zou controleren

Alles hieronder is **niet getest**. Doe het op een server zonder productie-inference.

1. Bepaal het type H200 en de NVLink-bruggen (zie [README, Eerst controleren](README.md#eerst-controleren)). Bij HGX stopt de proef hier.
2. Zet één GPU naar `vfio-pci`, start een VM met die GPU, installeer de driver in de VM en schakel MIG aan. Controleer of dezelfde profielen werken als op bare metal en of MIG opnieuw indelen in de VM zonder herstart gaat.
3. Start de host opnieuw. Controleer of de binding terugkomt en of de VM weer start, en of de vGPU-kaart bij de vGPU Manager blijft.
4. Draai de GPU Operator in de VM in containermodus en test een pod met een MIG-slice.
5. Maak op de overgebleven GPU MIG-backed vGPU's en start een KubeVirt-VM ([hoofdstuk 5](05-gpu-delen-mig-vgpu.md#proef)) terwijl de VM onder belasting draait.
6. Draai het terug: VM stoppen, GPU's terug naar `nvidia`, controleren met `nvidia-smi` op de host.

## Wat dit betekent voor de conclusie

De conclusie van [hoofdstuk 10](10-conclusie.md) blijft staan: containers en vGPU-VM's kunnen niet op dezelfde node, en gedocumenteerd lukt "één kaart vGPU en drie kaarten MIG" alleen met twee servers. Nieuw is dat een VM-laag op één server dit in principe kan omzeilen, omdat de typen dan op twee nodes zitten. Dat is niet gevalideerd en alleen kansrijk met PCIe-kaarten (H200 NVL) zonder bruggen die de 3+1-verdeling doorsnijden. **A**

## Open punten

- **Niet gevonden:** een NVIDIA-bron die passthrough voor 3 GPU's en vGPU voor 1 GPU in dezelfde server als geheel beschrijft of valideert, en of NVIDIA support geeft op die indeling.
- **Niet gevonden:** of de vGPU Manager van de GPU Operator GPU's met rust laat die al aan `vfio-pci` hangen, en hoe je dat bij het opstarten per PCI-adres regelt.
- **Niet gevonden:** of MIG-modus en slices in een passthrough-VM probleemloos opnieuw in te delen zijn (de MIG-pagina zegt niets over GPU-reset). [B101]
- **Niet geverifieerd:** of een VM met drie H200's start zonder extra instellingen voor het geheugenvenster (grote BAR's); dezelfde vraag staat bij [KubeVirt in de README](README.md#risicos-en-open-punten).
- **Niet gevonden:** of een door NVLink gebrugde kaart vGPU's mag draaien terwijl zijn partner in passthrough staat.
- **Niet gevonden:** of shared NVSwitch en vGPU op één HGX-bord samen kunnen; de rest van de Fabric Manager-gids (na teken 200000 van 262095) is niet gelezen.
- **Niet gevonden:** of eigen partities van 3 GPU's op HGX kunnen.
- **Niet gevonden:** of NVIDIA vGPU for Compute op HGX H200 met KVM wordt ondersteund. Vraag het aan NVIDIA of de reseller.
- **Niet onderzocht:** de vGPU-VM's beheren met libvirt in plaats van KubeVirt; een KubeVirt-VM als Kubernetes-node van dezelfde host.
- **Tegenspraak in bronnen, klein:** de pagina van release 8.1 en een zoekfragment ervan zijn niet eenduidig over de release waarin HGX B300 op Linux KVM werd toegevoegd (8.0 of 8.1). [B107]
- **Niet getest:** alles in dit hoofdstuk.
