# 6. vGPU en MIG combineren voor een VM-aanbod

Markering: **G** = gedocumenteerd, **A** = afgeleid (eigen conclusie). `[Bn]` verwijst naar [bronnen.md](bronnen.md).

Toegevoegd op 2026-12-11. Bouwt voort op [hoofdstuk 5](05-gpu-delen-mig-vgpu.md). Wat daar al staat (licentie, routes A en B, herstart) wordt hier niet herhaald.

**Alle commando's en configuratie in dit hoofdstuk zijn niet getest.**

## Antwoord

**Ja. vGPU en MIG combineren heet MIG-backed vGPU. Het werkt met KubeVirt via route A uit hoofdstuk 5, ook met verschillende formaten naast elkaar op één H200.** Elke VM krijgt een vGPU op een eigen MIG-instance. Wat niet kan: MIG-backed en time-sliced op dezelfde GPU.

| Vraag | Antwoord | | Bron |
|---|---|---|---|
| vGPU en MIG combineren | Ja. Elke vGPU draait op een eigen GPU-instance met eigen rekeneenheden en geheugen. | G | B29 |
| Met KubeVirt | Ja, via route A: de GPU Operator maakt MIG en vGPU's aan, NVIDIA's device plugin biedt ze aan, KubeVirt geeft ze aan VM's. | G | B11, B41, B42 |
| Verschillende formaten op één GPU | Ja. NVIDIA noemt gelijke én gemengde MIG-backed indelingen ondersteund. Niet elke combinatie is geldig. Het voorbeeld van NVIDIA is een B200; voor H200 is geen lijst gevonden. | G | B29 |
| Het formaat kiezen in KubeVirt | Elk vGPU-type krijgt een eigen resourcenaam. De gebruiker kiest het formaat per VM. | A | B42, B2 |
| MIG-backed en time-sliced op dezelfde GPU | Nee. Voor time-sliced moet MIG op die GPU uit, en de vGPU Device Manager weigert zo'n mengvorm. NVIDIA schrijft nergens uitdrukkelijk "kan niet"; het volgt uit de procedure. | G | B48, B49, B41 |
| Per GPU een andere modus op één server | Waarschijnlijk wel: MIG staat per GPU aan of uit en de configuratie kan per GPU-nummer verschillen. Niet gezien in een bron die dit uitdrukkelijk zegt. | A | B48, B41 |
| Naast inference-containers op dezelfde node | Nee. Een node is voor GPU-containers óf voor VM's met vGPU. | G | B11 |

## Hoe het in elkaar zit

```mermaid
flowchart TD
    G[Fysieke H200] --> M[MIG-modus aan, per GPU]
    M --> I["GPU-instances, bv. 4g.71gb + 2g.35gb + 1g.18gb"]
    I --> V["Per instance een vGPU: H200-4-71C, H200-2-35C, H200-1-18C"]
    V --> R[Per type een eigen resource in Kubernetes]
    R --> VM[Elke VM kiest een formaat met deviceName]
```

De vGPU Device Manager (v0.5.2) vertaalt de gekozen indeling zelf naar een MIG-configuratie, past die toe en maakt daarna pas de vGPU's aan. **G** [B41] Je hoeft MIG dus niet apart in te stellen. MIG staat per GPU aan of uit (`nvidia-smi -i <gpu> -mig 1`); voor time-sliced vGPU's of passthrough moet MIG op die GPU uit. **G** [B48] NVIDIA's device plugin (v1.6.1) start voor elk vGPU-type dat op de node staat een eigen plugin. **G** [B42]

## Formaten kiezen

Typenamen voor H200 NVL; een HGX H200 heeft dezelfde indeling met een `X` in de naam (`H200X-...`). **G** [B46] Een eigen aanbod kan er zo uitzien:

| Aanbod | Type | Per GPU | Opmerking |
|---|---|---|---|
| Klein, 18 GB | H200-1-18C | 7 | Meeste VM's |
| Middel, 35 GB | H200-2-35C | 3 | Meer rekenkracht dan 1-35C |
| Middel, 35 GB | H200-1-35C | 4 | Eén rekeneenheid, 35 GB; past bij geheugenzware, lichte taken (**A**) |
| Groot, 71 GB | H200-3-71C | 2 | |
| Groot, 71 GB | H200-4-71C | 1 | Meer rekenkracht dan 3-71C |
| Hele GPU, 141 GB | H200-7-141C | 1 | |

Er bestaat ook `H200-1-18CME`: 1 per GPU, met media-extensies. Zo leest de code van de vGPU Device Manager het achtervoegsel `ME`; wat dat in de praktijk toevoegt is niet uitgezocht. **G** [B46, B41]

**Combineren.** Het middelste cijfer in de typenaam is het aantal rekeneenheden (`4` in `H200-4-71C`). Een GPU heeft er 7, dus de som per GPU is maximaal 7. **A** Dat is een bovengrens: MIG kent daarnaast plaatsingsregels, dus niet elke som past. NVIDIA's lijst met geldige combinaties voor H200 is niet gevonden. Het voorbeeld in NVIDIA's documentatie (4 + 2 + 1) is voor een B200. **G** [B29] Probeer de gewenste indeling in de proef uit.

| Indeling per GPU | Som | Status |
|---|---|---|
| 7 × 1-18C | 7 | Staat als enkel type in NVIDIA's standaardconfiguratie. **G** [B51] |
| 2 × 3-71C | 6 | Idem. **G** [B51] |
| 4-71C + 2-35C + 1-18C | 7 | Voor H200 niet geverifieerd. **A** |

## Configureren

1. Een eigen ConfigMap met de gewenste indelingen: [vgpu-device-manager-gemengd.yaml](voorbeelden/vgpu-device-manager-gemengd.yaml). Een eigen ConfigMap **vervangt** de standaardlijst van de operator; de operator maakt de standaardlijst dan niet aan. **G** [B51] Neem dus ook de indelingen op die je nog met een enkel type wilt kiezen.
2. Koppel hem in de `ClusterPolicy` met `vgpuDeviceManager.config.name`, en kies met `config.default` de indeling voor nodes zonder label. **G** [B11, B51]
3. Kies per node een indeling met het label `nvidia.com/vgpu.config`. De uitkomst staat in het label `nvidia.com/vgpu.config.state`. **G** [B11, B41]
4. Geef elk formaat vrij in KubeVirt: [kubevirt-vgpu-mig-gemengd.yaml](voorbeelden/kubevirt-vgpu-mig-gemengd.yaml). Eén regel per formaat.

De resourcenaam is de typenaam zoals de host die meldt, met een onderstrepingsteken voor elke spatie, bijvoorbeeld `nvidia.com/NVIDIA_H200-2-35C`. **A** [B42] Controleer de namen op de node:

```bash
# Alleen lezen. Typenamen die de host aanbiedt (in de pod van de vGPU Manager)
kubectl exec -n gpu-operator <vgpu-manager-pod> -- nvidia-smi vgpu -s

# Naam van elk type zoals KubeVirt het ziet (op de node zelf)
cat /sys/class/mdev_bus/*/mdev_supported_types/*/name

# Resultaat na het labelen
kubectl get node <node-naam> -L nvidia.com/vgpu.config,nvidia.com/vgpu.config.state
kubectl get node <node-naam> -o json | jq '.status.allocatable | with_entries(select(.key | startswith("nvidia.com/")))'
```

> **Waarschuwing:** een andere indeling kiezen verwijdert de bestaande vGPU's op die node en zet de GPU-onderdelen van de operator tijdelijk stil. Stop eerst alle VM's. **G** [B11] Terugdraaien: het label op de vorige indeling zetten, of `nvidia.com/gpu.workload.config=container` zoals in hoofdstuk 5.

Laat de DaemonSet `virt-handler` herstarten als de vGPU's pas na KubeVirt zijn aangemaakt (zie hoofdstuk 5).

**Wat de vGPU Device Manager doet als het misgaat.** De opties `WITH_REBOOT` en `WITH_SHUTDOWN_HOST_GPU_CLIENTS` staan standaard uit, en de DaemonSet van de operator zet ze niet aan. **G** [B41, B51] Houdt iets de GPU vast, dan lukt het omschakelen van de MIG-modus niet en herstart de node niet vanzelf. **A** Je kunt de opties aanzetten via `vgpuDeviceManager.env` in de operator-values. **A** Zet `WITH_REBOOT` alleen aan op een node waar een herstart kan.

## Na een herstart

- MIG-modus en slices blijven op H200 niet bewaard (hoofdstuk 5). `mdevctl` kan een MIG-backed vGPU niet bewaren, omdat de MIG-instances na een herstart weg zijn. **G** [B49]
- De vGPU Device Manager past bij het starten de gekozen indeling opnieuw toe. **A** [B41] Test dit met een echte herstart.
- Voor time-sliced vGPU's met verschillende groottes valt de gemengde modus op KVM na een herstart terug naar de standaard. **G** [B49] Zulke vGPU's ondersteunen ook alleen de schedulers Best Effort en Equal Share. **G** [B47] Dit gaat over time-sliced, niet over MIG-backed. **A**

## Wat blijft beperkt

| Beperking | Bron |
|---|---|
| Meerdere VM's op één MIG-instance (time-sliced, MIG-backed): alleen RTX PRO 6000 en RTX PRO 4500 Blackwell, niet H200. **G** | B29, B50, B60 |
| Windows-VM's gebruiken op H200 geen MIG-backed type. **G** | B29, B60 |
| Live migratie niet tussen verschillende MIG-profielen; de doelhost moet dezelfde MIG-indeling hebben. **G** | B29, B60 |
| Geen P2P/NVLink bij MIG-backed: alleen time-sliced vGPU's met de hele framebuffer doen P2P, ook bij NVSwitch (hoofdstuk 5). **G** | B61, B62, B64 |
| Route B: KubeVirt kan formaten niet uit elkaar houden (hoofdstuk 5). | B2 |
| Route B met MIG: de OpenStack-gids zegt dat MIG daar niet ondersteund wordt, terwijl NVIDIA's gids MIG-backed stappen onder SR-IOV heeft. **Tegenspraak;** de OpenStack-beperking kan bij OpenStack zelf horen. Niet uitgezocht. | B45, B49 |

## Licentie: de telling is onduidelijk

Hoofdstuk 5 zegt dat één licentie tot 16 vGPU's op een GPU dekt. NVIDIA's licentiepagina zegt dat ook, maar zegt in dezelfde tekst dat er één licentie per vGPU hoort bij elke VM. De pagina legt niet uit hoe die twee samengaan. **Tegenspraak** [B32] Bij 7 VM's per H200 kan het verschil gaan om 1 of 7 licenties per GPU. Vraag het NVIDIA of de reseller voordat je aantallen bestelt. Hoe de licentie bij een H200 NVL (inbegrepen per GPU, **G** [B34]) telt bij MIG-backed vGPU's is niet gevonden. NVIDIA's licentiegids koopt per fysieke GPU en noemt vGPU niet; zie [hoofdstuk 8](08-kosten-vgpu-op-mig.md#wat-nvidia-per-gpu-per-vgpu-en-per-server-telt) voor de lezing en een controle in de licentieserver. **G** [B67]

## Een VM-aanbod naast inference

De node is óf voor containers óf voor VM's. **G** [B11] Heb je maar één GPU-node, dan haalt een VM-aanbod op die node de GPU's bij de inference weg. Opties:

| Optie | Wat het betekent | Let op |
|---|---|---|
| Aparte GPU-node voor VM's | De ene node in VM-modus, de andere houdt containers | Vraagt minstens twee GPU-nodes |
| Alles in VM's | Ook inference draait in een VM met een grote vGPU (bv. 7-141C) | Eigen driver en licentie in elke VM, veel beheer. **A** |
| Geen VM's, wel een deel van een GPU | Containers met MIG-slices; zie [onderzoekswerkplek](../2026-12-onderzoekswerkplek/README.md) en [GPU opsplitsen](../2026-12-gpu-opsplitsen/README.md) | Gebruikers delen de kernel van de node |
| Per periode wisselen met het label | Dag-VM's, nacht-inference | Elke wissel stopt VM's en GPU-containers en kan een herstart vragen. Niet aanbevolen. **A** |

Opzet met twee soorten nodes (één voor vGPU op MIG-slices, één voor containers met MIG-slices), met configuratie en voorbeelden: [hoofdstuk 9](09-vgpu-en-mig-naast-elkaar.md).

## Proef

Aanvulling op [de proef in hoofdstuk 5](05-gpu-delen-mig-vgpu.md#proef), op een node zonder productie-inference:

1. Begin met één indeling met één formaat. Controleer VM, guest driver en licentie.
2. Maak daarna de gemengde indeling uit het voorbeeld. Past `H200-4-71C` + `H200-2-35C` + `H200-1-18C` niet, kijk dan met `nvidia-smi mig -lgip` welke profielen er zijn en probeer een andere som.
3. Start één VM per formaat en controleer met `nvidia-smi` in de VM dat hij alleen zijn eigen formaat ziet.
4. Wissel van indeling met het label en kijk of de VM's en vGPU's zoals bedoeld verdwijnen en terugkomen.
5. Herstart de node en kijk of de indeling zonder handwerk terugkomt.

**Controle tegen release 8.4 (14-12-2026).** NVIDIA's pagina over MIG-backed vGPU in release 8.4 en die in release 9.1 (beide laatst bijgewerkt op 25-11-2026) zeggen hetzelfde over de punten in dit hoofdstuk: elke GPU met MIG, gelijke en gemengde indelingen (niet elke combinatie is geldig), Windows-VM's niet op H200, geen live migratie tussen verschillende MIG-profielen. **G** [B60, B29] De 8.4-pagina geeft geen H200-typenamen en geen aanmaakstappen (alleen een B200-voorbeeld en verwijzingen naar de configuratiepagina's) en zegt niets over Kubernetes, KubeVirt, P2P, licenties of driverversies. **G** [B60] De documentatie van release 8.4 hoort bij GPU Operator 26.7.3, de versie waar dit onderzoek van uitgaat. **G** [B65]

## Open punten

- **Niet gevonden:** NVIDIA's lijst met geldige MIG-combinaties voor H200.
- **Niet gevonden:** een uitdrukkelijke NVIDIA-zin dat MIG-backed en time-sliced niet op dezelfde GPU kunnen. De procedures en de code van de vGPU Device Manager wijzen die kant op.
- **Niet geverifieerd:** of een node met een GPU in MIG-backed en een andere in time-sliced modus in de praktijk werkt.
- **Tegenspraak:** de licentietelling (B32) en MIG bij SR-IOV (B45 tegenover B49).
