# 1. Vrijheid in vier lagen, en waarom KubeVirt hier moeilijk is

Markering: **G** = gedocumenteerd (documentatie of broncode), **A** = afgeleid (eigen conclusie), **T** = getest op 2026-12-15 in een Linux-omgeving zonder cluster en zonder GPU. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

## Wat "vrijer" kan betekenen

| Laag | De onderzoeker wil… | Daarvoor is nodig | Kan in een pod? |
|---|---|---|---|
| 1 | eigen Python-pakketten (pip, conda of mamba), eigen omgevingen, een terminal, een IDE | schrijfbare home-map, een interne pakketindex | Ja, zonder root |
| 2 | systeempakketten installeren met `apt`, software compileren, `sudo` | root in de werkplek | Ja, met voorbehoud (zie hieronder) |
| 3 | Docker of Podman draaien, eigen containers bouwen | extra rechten of een speciale runtime | Alleen met Sysbox, Envbox, rootless Podman of een privileged hulpcontainer |
| 4 | eigen kernel, systemd-diensten, kernelmodules, een eigen Kubernetes | een echte VM | Nee |

Welke laag de onderzoekers echt missen, is niet bekend. Laag 1 en 2 zijn de aanname; de rest van dit onderzoek beschrijft per laag wat kan.

## Wat een VM anders doet dan een pod

In een VM blijft alles staan wat je installeert, ook systeempakketten. In een pod zijn bestanden in de container vluchtig: ze verdwijnen als de container stopt, en alleen bestanden op een volume blijven. **G** [B4]

Gevolgen **A**:

- `sudo apt install` in een pod werkt (mits er een interne apt-bron is), maar de installatie is weg na een herstart. Wat blijft, staat in de home-map: virtuele omgevingen, `pip install --user`, conda- of mamba-omgevingen, zelf gecompileerde programma's.
- Conda en mamba kunnen ook bibliotheken en compilers in een omgeving in de home-map zetten. Daarmee is vaak geen root nodig.
- Voor vaste wensen (een systeempakket dat iedereen nodig heeft) is het beter dat een beheerder het image uitbreidt dan dat elke onderzoeker het zelf installeert.

## Waarom KubeVirt hier niet past

Samenvatting van het [onderzoek naar KubeVirt](../2026-12-kubevirt-gpu/10-conclusie.md) **G** [B23]; lees daar de bronnen:

- Een GPU-node draait in één modus: containers, VM met een hele GPU (doorgeven), of VM met vGPU. Op een node in VM-modus ontbreken stuurprogramma en device plugin voor containers, dus ook voor MIG-slices voor containers.
- Een stuk van een GPU in een VM is alleen mogelijk als vGPU (ook op een MIG-slice). Dat vraagt een NVIDIA AI Enterprise-licentie en een passende kernel en driver.
- Met Dynamic Resource Allocation krijgt een VM alleen hele GPU's.
- Gevolg: op één server met meerdere kaarten kun je niet tegelijk VM's met een stuk GPU en GPU-containers (vLLM, JupyterHub) aanbieden. Dat kan wel met een aparte node voor VM's.
- KubeVirt-VM's zónder GPU kunnen wel naast de GPU-containers draaien, maar daar hebben onderzoekers voor GPU-werk weinig aan.

Twee andere "VM-achtige" opties lossen dit niet op:

- **Kata Containers** geeft alleen hele GPU's door: alle GPU's van de node gaan naar één Kata-VM, een deel van de GPU's configureren wordt niet ondersteund, vGPU ook niet, MIG staat niet in de documentatie. **G** [B9]
- **gVisor** biedt `/dev/nvidia-caps` (voor MIG) niet aan en eist een strikt passende driverversie. **G** [B10] Het is bovendien isolatie, geen extra vrijheid.

## Root in een pod: twee soorten

**Gewone root.** Zonder user namespace is root in de pod ook gebruiker 0 op de node. De kernel en de capabilities begrenzen wat die kan, maar een uitbraak levert root op de node. Pod Security `restricted` weigert zulke pods; `baseline` staat ze toe zolang ze alleen capabilities uit de standaardlijst gebruiken. **G** [B3] Sudo en apt hebben die standaard-capabilities nodig en mogen rechten verhogen, dus passen alleen in een namespace met `baseline`. **A**

**Root met een user namespace** (`hostUsers: false`). Root in de pod is op de node een gewone gebruiker zonder rechten. **G** [B1] Daardoor werkt `apt` zonder dat een uitbraak root op de node geeft. Eisen en gevolgen:

| Onderdeel | Eis of gevolg | Bron |
|---|---|---|
| Kubernetes | functie `UserNamespacesSupport`: beta en standaard aan in 1.33 t/m 1.35, stabiel (niet meer uit te zetten) vanaf 1.36 | **G** [B2] |
| Kernel | Linux 6.3 of nieuwer, omdat tmpfs pas dan idmap mounts kent (service-account-tokens en secrets gebruiken tmpfs) | **G** [B1] |
| Bestandssystemen | alle volumes van de pod moeten idmap mounts ondersteunen; ext4, xfs, btrfs, tmpfs en overlayfs kunnen, NFS niet | **G** [B1] |
| Runtime | containerd 2.0 of nieuwer (of CRI-O 1.25+), met runc 1.2+ of crun 1.9+ | **G** [B1][B22] |
| RKE2 | RKE2 v1.33.13+rke2r2 bundelt containerd v2.2.6 en runc v1.4.3. De versie op jullie cluster is niet bekend | **G** [B21] |
| Beperkingen | geen `hostNetwork`, `hostIPC`, `hostPID`; geen raw block volumes | **G** [B1] |
| Volumes | eigenaarschap van bestanden is gelijk aan dat zonder user namespace, dus een home-volume kan worden gedeeld met een pod zonder user namespace als de uid gelijk is | **G** [B1] |
| Pod Security | `runAsNonRoot` en `runAsUser` worden niet getoetst; de eisen voor capabilities en rechten verhogen in `restricted` blijven gelden | **G** [B1][B3] |

Het laatste punt betekent dat root met sudo of apt ook met een user namespace in een `baseline`-namespace hoort. **A**

## Gebruik met een GPU: de bronnen spreken elkaar tegen

| Bron | Zegt | Geldt voor |
|---|---|---|
| Documentatie GPU Operator, pagina over CDI, bekende problemen | Pods met `spec.hostUsers: false` worden niet ondersteund, omdat de `nvidia-cdi-hook` als de omgezette gebruiker draait en het OCI-bestand `config.json` niet kan lezen. Omweg: het veld weglaten of op `true` zetten. **G** [B5] | GPU Operator 26.7 |
| Issue 2226 van de container toolkit (gesloten op 2026-11-24, oplossing in PR 2236) | Met toolkit 1.20.1 werkte `hostUsers: false` met de nvidia-runtime. Toolkit 1.20.2 voegde een `void`-mount van `/dev/null` toe aan de CDI-specificatie en dat gaf `MOUNT_ATTR_IDMAP`-fouten voor elke container. Terugzetten naar 1.20.1 loste het op. **G** [B6] | Toolkit 1.20.1 en 1.20.2; omgeving van de melder: k3s, kernel 6.8, een GeForce-kaart (dus **geen** MIG) |
| Changelog toolkit v1.20.3 (2026-12-11) | Draait de wijziging met de `void`-mount terug. **G** [B7] | Toolkit 1.20.3 |
| Standaardwaarden GPU Operator v26.7.3 | De operator rolt standaard toolkit v1.20.2 uit. **G** [B8] | GPU Operator v26.7.3 |
| Issue 648 van de container toolkit | User namespaces met rootless Podman: `nvidia-cdi-hook` kan `config.json` niet lezen. Open, laatste melding 2026-07-03, geen oplossing gevonden. **G** [B7] | Podman, niet Kubernetes |

**Wat dit betekent (A):**

- De documentatie zegt "niet ondersteund". Een issue laat zien dat het met één toolkit-versie werkte en met een andere niet, en dat de oorzaak is teruggedraaid in 1.20.3.
- De standaardinstallatie van de operator levert de versie die volgens het issue stukgaat. Wie `hostUsers: false` met GPU wil proberen, moet toolkit 1.20.3 (of nieuwer) kiezen.
- Dat het met een MIG-slice werkt is nergens aangetoond. Het issue gebruikt een kaart zonder MIG, en MIG-slices hebben extra apparaten (`/dev/nvidia-caps`) die ook idmap mounts moeten doorstaan. Of dat geldt, is niet gevonden.
- Ik heb dit niet kunnen beslissen met bronnen. **Test T2** ([hoofdstuk 3](03-opzet-en-testen.md#tests-op-het-cluster)) beslist. Tot die tijd: GPU-pods zonder `hostUsers: false`, en root-vrijheid alleen in pods zonder GPU.

## Bouwen zonder GPU, draaien met GPU (voorstel)

Als T2 faalt, of als root bij GPU-pods niet gewenst is, kan het werk in twee stappen. **A**

1. De onderzoeker bouwt zijn omgeving in een werkplek met root, zonder GPU en met `hostUsers: false`: conda- of mamba-omgevingen, virtuele omgevingen, gecompileerde programma's, alles in de home-map.
2. Daarna start hij een werkplek met een GPU-slice, zonder root, op dezelfde home-volume. Het eigenaarschap van bestanden is gelijk, dus de omgeving is bruikbaar. **G** [B1]

Beperkingen: systeempakketten uit `apt` gaan niet mee; een volume met toegang `ReadWriteOnce` hoort maar bij één pod tegelijk te horen (JupyterHub start per gebruiker toch één server); en het is niet getest. Een root-werkplek zonder GPU hoort bij voorkeur op een node zonder GPU, zodat een uitbraak niet bij de modellen en data van andere gebruikers komt. Of zo'n node er is, is niet bekend.
