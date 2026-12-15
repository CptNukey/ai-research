# 5. Een GPU delen over meerdere VM's

Markering: **G** = gedocumenteerd, **A** = afgeleid (eigen conclusie). `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Alle commando's en configuratie in dit hoofdstuk zijn niet getest.**

## Antwoord

**Ja, dat kan, met NVIDIA vGPU.** De beste vorm is **MIG-backed vGPU**: elke VM krijgt een MIG-slice met eigen geheugen en rekeneenheden. Op een H200 passen er tot 7 VM's op één GPU. **G** [B27]

Drie voorwaarden bepalen of het bij jullie kan:

1. Een licentie voor NVIDIA AI Enterprise. Bij H200 NVL zit die erbij.
2. De kernel van de node. Die bepaalt of de GPU Operator het werk doet of jijzelf.
3. De hele node gaat in VM-modus. GPU-containers kunnen daar niet naast draaien.

Verschillende formaten op één GPU, MIG-backed met time-sliced mengen en een VM-aanbod naast inference: zie [hoofdstuk 6](06-vgpu-met-mig-combineren.md).

## De mogelijkheden

| Manier | Meerdere VM's per GPU | Scheiding tussen gebruikers | Licentie | Oordeel |
|---|---|---|---|---|
| MIG-backed vGPU | ja, tot 7 | in hardware (**G** [B29]) | AI Enterprise | **Aanbevolen** |
| Time-sliced vGPU | ja, tot 32 | geheugen verdeeld, rekentijd om de beurt | AI Enterprise | Alleen voor licht werk |
| Passthrough, MIG binnen de VM | nee: 1 VM, meerdere gebruikers daarin | gebruikers delen de kernel van die VM | geen | Terugvaloptie |
| Passthrough | nee | volledig | geen | Niet wat je wilt |
| Een MIG-slice via passthrough doorgeven | n.v.t. | n.v.t. | n.v.t. | Bestaat niet: een slice is geen los PCI-device (**A**) |

Meerdere VM's op **dezelfde** MIG-slice (time-sliced, MIG-backed) noemt NVIDIA alleen voor RTX PRO-kaarten, niet voor H200. **G** [B28, B50]

## Formaten

Voor H200 NVL (PCIe). Een HGX H200 heeft dezelfde indeling met de naam `H200X-...`. **G** [B27, B41]

| MIG-backed type | Geheugen | MIG-profiel | VM's per GPU | Op 4 GPU's |
|---|---|---|---|---|
| H200-1-18C | 18 GB | 1g.18gb | 7 | 28 |
| H200-1-35C | 35 GB | 1g.35gb | 4 | 16 |
| H200-2-35C | 35 GB | 2g.35gb | 3 | 12 |
| H200-3-71C | 71 GB | 3g.71gb | 2 | 8 |
| H200-4-71C | 71 GB | 4g.71gb | 1 | 4 |
| H200-7-141C | 141 GB | 7g.141gb | 1 | 4 |

Time-sliced types lopen van H200-4C (32 per GPU) via H200-17C (8) en H200-35C (4) tot H200-141C (1). **G** [B27] Hoeveel licenties je nodig hebt is onduidelijk: NVIDIA's licentiepagina zegt zowel "één licentie per vGPU" als "één licentie dekt tot 16 vGPU's op een GPU". **Tegenspraak** [B32] Zie [hoofdstuk 6](06-vgpu-met-mig-combineren.md#licentie-de-telling-is-onduidelijk).

Reken ook CPU en geheugen na. 28 VM's met elk 64 GiB is al 1,75 TiB, zonder de rest van het platform. **A**

Bij MIG-backed vGPU is er geen GPU-to-GPU-verkeer (P2P over NVLink). NVIDIA's P2P-pagina's in release 8.2 en 9.1 zeggen dat alleen time-sliced vGPU's het ondersteunen, en dan alleen een vGPU met de hele framebuffer van een GPU: op H200 is dat H200-141C (NVL) of H200X-141C (SXM). **G** [B61, B62] Een oudere pagina (release 7) zei dit ook al. **G** [B30] Hetzelfde geldt voor NVSwitch; NVLink-multicast is een NVSwitch-functie en valt daarmee onder dezelfde beperking. **G** [B64] **A** Een VM die meerdere GPU's met NVLink nodig heeft, past dus alleen met een time-sliced vGPU van de hele GPU, niet met MIG-slices. **A** Meerdere MIG-backed vGPU's aan één VM (zonder P2P) ondersteunt NVIDIA op KVM "op ondersteunde GPU's"; of H200 daarbij hoort, is niet nagegaan. **G** [B63] Windows-VM's kunnen op H200 geen MIG-backed type gebruiken. **G** [B29, B60]

## Wat je altijd nodig hebt

| Onderdeel | Toelichting |
|---|---|
| Licentie | H200 NVL: 5 jaar AI Enterprise per GPU inbegrepen, wel zelf activeren. **G** [B34] HGX H200: niet inbegrepen. **G** [B34] Prijzen: [hoofdstuk 8](08-kosten-vgpu-op-mig.md). |
| Licentieserver | In een air-gapped netwerk een eigen DLS (Delegated License Service). **G** [B33] |
| vGPU Manager (host) en guest driver (VM) | Uit NVIDIA's licentieportaal, versies bij elkaar passend. Bij raadplegen bestond AI Enterprise Infra 9.1 met Linux guest driver 620.70.10. **G** [B35] |
| SR-IOV | Aan in de BIOS. **G** [B11] |
| Node in VM-modus | Op deze node geen GPU-containers, dus ook geen inference. **G** [B11] |

**Zonder licentie** werkt een VM 20 minuten volledig; daarna zakt de rekenkracht naar vrijwel niets. Raakt een VM met licentie de server kwijt, dan werkt hij nog een tijd volledig door: bij de cloudvariant standaard 7 dagen, bij DLS instelbaar. **G** [B31] Bewaak de licentieserver dus als een productiedienst. **A**

Voor machines zonder netwerk noemt NVIDIA ook node-locked licenties via een bestand. De gevonden gids is van DLS 2.1.0; controleer dit voor de huidige versie. **G** [B33]

## Welke route: dat hangt af van de kernel

```mermaid
flowchart TD
    A[VM's met een deel van een GPU] --> L{Licentie voor AI Enterprise?}
    L -- nee --> T[Terugval: 1 VM per GPU met MIG erin, of JupyterHub houden]
    L -- ja --> K{Kernel ouder dan 6.0 en ondersteunt de hardware dat?}
    K -- ja --> RA[Route A: GPU Operator doet het werk]
    K -- nee --> RB[Route B: zelf instellen, buiten NVIDIA's KubeVirt-ondersteuning]
```

| | Route A | Route B |
|---|---|---|
| OS | Ubuntu 22.04, kernel < 6.0 | Ubuntu 24.04 of nieuwer |
| Hoe de host vGPU aanbiedt | mdev | SR-IOV VF's (vendor-specific VFIO) |
| vGPU's en MIG aanmaken | GPU Operator (vGPU Device Manager) | eigen script of systemd-unit |
| Resource in Kubernetes | NVIDIA's sandbox device plugin | device plugin van KubeVirt zelf |
| Formaten per node | per type een eigen resourcenaam (**A**) | in de praktijk één (**A** [B2]) |
| Ondersteund door NVIDIA met KubeVirt | ja (**G** [B12]) | niet vermeld (**G** [B12]) |

**Controleer of route A echt openstaat.** NVIDIA vGPU 20.0 ondersteunt Ubuntu 22.04 niet met een nieuwere HWE-kernel. **G** [B39] Nieuwe processors vragen om een nieuwere Ubuntu: Intel noemt voor Xeon 6 als minimum Ubuntu 24.04. **G** [B43] Die versie levert kernel 6.8 mee. **G** [B73] Intel noemt voor Xeon 6 alleen 24.04 en zegt niets over 22.04 met een nieuwere kernel; op zulke hardware valt route A dus waarschijnlijk af. **A** Voor AMD EPYC 9005 is geen vendor-neutrale bron gevonden die een minimum noemt; AMD's eigen overzicht liet zich met de ophaaltool niet betrouwbaar uitlezen. Vraag het na bij de leverancier van de hardware.

## Route A: kernel ouder dan 6.0

1. Bouw een vGPU Manager-image uit NVIDIA's `.run`-bestand met de Dockerfile voor `ubuntu22.04`, tag `<versie>-ubuntu22.04`. **G** [B11, B40] De container haalt bij het starten kernel headers op via `apt`. **G** [B40] Zorg dus voor een pakketmirror die hij bereikt. In de `ClusterPolicy` van v26.7.3 is daarvoor geen `repoConfig` bij `vgpuManager`, dus leg de mirror vast in het image. **A** [B14]
2. Voeg toe aan de values van de GPU Operator:

```yaml
sandboxWorkloads:
  enabled: true
  defaultWorkload: container
  mode: kubevirt
vgpuManager:
  enabled: true
  repository: registry.example.internal/nvidia
  image: vgpu-manager
  version: "<driver-versie>"
```

3. Zet de node om en kies het formaat. De naam komt uit de configuratie van de vGPU Device Manager; die stelt ook MIG in. **G** [B11, B41]

> **Waarschuwing:** alle GPU-containers op deze node verliezen hun GPU. Schaal ze eerst naar 0.

```bash
kubectl label node <node-naam> nvidia.com/vgpu.config=H200-1-18C --overwrite
kubectl label node <node-naam> nvidia.com/gpu.workload.config=vm-vgpu --overwrite
kubectl get node <node-naam> -o json | jq '.status.allocatable | with_entries(select(.key | startswith("nvidia.com/")))'
```

Terugdraaien: eerst alle GPU-VM's stoppen, dan `nvidia.com/gpu.workload.config=container` zetten. Reken op een herstart van de node. **A**

4. Geef de resource vrij in KubeVirt met [kubevirt-vgpu-mdev.yaml](voorbeelden/kubevirt-vgpu-mdev.yaml). De oude feature gate `DisableMDEVConfiguration` is sinds v1.8 vervangen door `mediatedDevicesConfiguration.enabled: false`. **G** [B6]

## Route B: Ubuntu 24.04 of nieuwer

### Wat wel en niet vanzelf gaat

- NVIDIA ondersteunt vGPU op Ubuntu 24.04 en 26.04 als hypervisor. KubeVirt op Kubernetes noemt NVIDIA daarbij niet. **G** [B35]
- KubeVirt v1.10.0 herkent een VF met de driver `nvidia` en een ingesteld vGPU-profiel, en biedt hem aan VM's aan. **G** [B2, B6]
- KubeVirt maakt geen VF's aan en kiest geen profiel. **G** [B2]
- De vGPU Device Manager (v0.5.2) en NVIDIA's KubeVirt device plugin (v1.6.1) werken alleen met mdev of `vfio-pci`. Die doen hier dus niets. **A** [B41, B42]
- KubeVirt selecteert VF's alleen op `vendor:device`. Verschillende formaten komen dan in dezelfde pot en een VM krijgt er willekeurig een. **G** [B2] Gebruik daarom één formaat per node. **A**

Installeer de vGPU Manager hier als pakket op de host (`nvidia-vgpu-ubuntu-<versie>_amd64.deb`) en laat de GPU Operator de node overslaan met `nvidia.com/gpu.deploy.operands=false`. Dat is minder bewegende delen dan de operator half gebruiken. **A** [B14, B36]

> **Waarschuwing:** dit haalt alle GPU-onderdelen van de operator van de node en vervangt de driver. Alle GPU-containers stoppen. Terugdraaien: het pakket verwijderen, het label weghalen en de node herstarten.

### vGPU's aanmaken

Uitvoeren als root op de node. **G** [B36, B37]

> **Waarschuwing:** MIG aanzetten lukt niet zolang iets de GPU gebruikt.

```bash
# 1. MIG aanzetten en slices maken (hier: 7x 1g.18gb op GPU 0)
nvidia-smi -i 0 -mig 1
nvidia-smi mig -lgip                          # profiel-ID's opzoeken
nvidia-smi mig -i 0 -cgi <profiel-id>,<profiel-id>,<profiel-id>,<profiel-id>,<profiel-id>,<profiel-id>,<profiel-id> -C

# 2. Virtual functions aanzetten
/usr/lib/nvidia/sriov-manage -e <domain:bus:slot.function>
ls -l /sys/bus/pci/devices/<gpu-adres>/ | grep virtfn

# 3. Per VM één VF een profiel geven
cd /sys/bus/pci/devices/<vf-adres>/nvidia
cat creatable_vgpu_types                      # zoek het ID van H200-1-18C
echo <type-id> > current_vgpu_type
cat gpu_instance_id                           # op welke slice hij zit

# 4. Device ID van de VF, nodig voor KubeVirt
lspci -nn -s <vf-adres>
```

Terugdraaien (eerst de VM's stoppen):

```bash
echo 0 > /sys/bus/pci/devices/<vf-adres>/nvidia/current_vgpu_type   # per VF
nvidia-smi mig -i 0 -dci && nvidia-smi mig -i 0 -dgi                # slices verwijderen
nvidia-smi -i 0 -mig 0
```

### Na een herstart is alles weg

Op H200 blijft MIG-modus niet bewaard, en de slices ook niet. **G** [B38] De VF's zijn na een herstart of driver-herlaad ook verdwenen. **G** [B36] Zet de stappen daarom in een systemd-unit die vóór RKE2 draait. **A**

KubeVirt zoekt devices bij het starten van `virt-handler` en bij een configuratiewijziging. Heb je de vGPU's later aangemaakt, herstart dan `virt-handler` (`kubectl rollout restart daemonset/virt-handler -n kubevirt`). **A** [B6]

### KubeVirt instellen

Gebruik [kubevirt-vgpu-sriov.yaml](voorbeelden/kubevirt-vgpu-sriov.yaml). Zet hier **geen** `externalResourceProvider: true`: KubeVirt moet de VF's zelf aanbieden. **G** [B2]

## In de VM

Gelijk aan [vm-gpu.yaml](voorbeelden/vm-gpu.yaml), met een andere resourcenaam en zonder virtueel beeldscherm:

```yaml
gpus:
  - name: gpu0
    deviceName: nvidia.com/<VGPU_RESOURCE_NAME>
    virtualGPUOptions:
      display:
        enabled: false   # alleen CUDA; bij mdev staat dit anders standaard aan
```

- Installeer in de golden image de **vGPU guest driver**, niet de datacenter-driver. **A**
- Zet het client configuration token van de licentieserver in de VM. **G** [B33] Behandel het als geheim: niet in git.
- Open in de NetworkPolicy het verkeer naar de licentieserver ([networkpolicy.yaml](voorbeelden/networkpolicy.yaml), laatste regel; poort 443 is een aanname). **A**
- Pas de resourcenaam ook aan in [blokkeer-gpu-in-pods.yaml](voorbeelden/blokkeer-gpu-in-pods.yaml). **A**

## Veiligheid

- Bij vGPU verwerkt NVIDIA-software op de host opdrachten uit de VM. Dat is meer aanvalsoppervlak dan passthrough. Volg NVIDIA's security bulletins. **A**
- MIG scheidt de slices in hardware. **G** [B29] Time-slicing doet dat voor rekentijd niet; kies het niet bij gevoelige data. **A**
- Voordeel: de host kan vGPU's monitoren, bij passthrough niet. **G** [B35]
- Een gebruiker met root in de VM kan het licentietoken lezen. **A**

## Zonder licentie: alternatieven

**Eén VM per GPU met MIG erin.** De VM krijgt de hele H200 via passthrough, zet binnenin MIG aan en meerdere gebruikers of containers delen de VM. Werkt op de ondersteunde passthrough-route. De gebruikers zijn onderling niet door een VM gescheiden. **A**

**JupyterHub met MIG houden en harden.** gVisor is geen extra laag: het ondersteunt geen MIG. **G** [B44]

## Niet gevonden of niet zeker

- Of NVIDIA support geeft op KubeVirt met vGPU op Ubuntu 24.04 of nieuwer. Vraag dit aan NVIDIA of de leverancier.
- Of NVLink-bruggen iets in de weg staan bij MIG-backed vGPU. De regel uit [hoofdstuk 1](01-gpu-opties.md#nvlink-controleer-dit-eerst) gaat over passthrough.
- Welke vGPU Manager-versies getest zijn met GPU Operator v26.7.3.
- **Tegenspraak:** volgens de OpenStack-documentatie werkt route B ook op 22.04 met kernel 6.8 [B45]; NVIDIA vGPU 20.0 ondersteunt 22.04 met HWE-kernel niet [B39].

## Proef

| Stap | Klaar als |
|---|---|
| 1. Licentie activeren, software downloaden, DLS inrichten | DLS toont de licenties |
| 2. Eén formaat kiezen, vGPU's aanmaken | Resource met het juiste aantal zichtbaar op de node |
| 3. Eén VM | `nvidia-smi -q` toont `Licensed`; CUDA-test werkt |
| 4. Twee VM's op dezelfde GPU | Geen van beide ziet geheugen of processen van de ander |
| 5. Langer dan 20 minuten draaien | Snelheid blijft gelijk |
| 6. Node herstarten | vGPU's komen vanzelf terug |
| 7. Terugdraaien | Node weer in container-modus en inference werkt |
