# Een vrijere werkplek voor onderzoekers dan JupyterHub: wat kan er naast KubeVirt?

**Status:** afgerond
**Laatst bijgewerkt:** 2026-12-16
**Versies:** Kubernetes 1.33 t/m 1.37 (user namespaces), NVIDIA GPU Operator v26.7.3, NVIDIA container toolkit 1.20.1 t/m 1.20.3, Zero to JupyterHub 4.4.5, KubeSpawner 7.1.0, Jupyter docker-stacks (commit 96f61c4), Coder 2.40.1, Sysbox 0.7.2, Slinky slurm-operator 1.3.0, Kasm Workspaces 1.19, Open OnDemand 4.2

Markering: **G** = gedocumenteerd (documentatie of broncode), **A** = afgeleid (eigen conclusie), **T** = getest op 2026-12-15 in een Linux-omgeving **zonder cluster en zonder GPU**. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Niets in dit onderzoek is op een cluster of GPU getest.** De voorbeelden zijn alleen gecontroleerd op geldigheid (schema's, syntaxis, Pod Security). Hoofdstuk 3 bevat de tests die op het cluster nog moeten.

## Vraag

Onderzoekers moeten op het Kubernetes-platform met een deel van een GPU modellen kunnen trainen en gebruiken (PyTorch, neurale netwerken), in een omgeving waar ze Python kunnen draaien en pakketten kunnen installeren. JupyterHub kan dat, maar het zou fijn zijn als er ook een systeem is dat vrijer is en waarmee je meer kunt. Daarvoor werd KubeVirt overwogen. Dat blijkt lastig op een cluster waar ook containers als vLLM draaien. Wat is er wél mogelijk, en is er een ander product?

## Antwoord en advies

**Voor wat onderzoekers meestal met "vrijer" bedoelen heb je geen VM nodig, en KubeVirt past hier inderdaad slecht.** Het meeste kan in gewone pods op dezelfde GPU-slices als vLLM en JupyterHub. Alleen een eigen kernel, systemd of kernelmodules vraagt echt een VM, en die hoort dan op een aparte GPU-node.

**Waarom KubeVirt hier moeilijk is.** Een node draait voor GPU's in één modus: containers, VM met een hele GPU, of VM met vGPU. Op een node in VM-modus draaien geen containers met een GPU-slice. Op één server met meerdere kaarten kun je dus niet beide aanbieden. **G** [B23] Zie [hoofdstuk 1](01-vrijheid-en-grenzen.md#waarom-kubevirt-hier-niet-past).

**Wat "vrijer" betekent, in vier lagen** (uitleg in [hoofdstuk 1](01-vrijheid-en-grenzen.md)):

| Laag | Wil de onderzoeker… | Kan in een pod op de GPU-node? |
|---|---|---|
| 1 | eigen pakketten (pip, conda), een terminal, een IDE | **Ja**, zonder root, met een interne pakketindex |
| 2 | `apt install`, compileren, `sudo` | **Ja, met voorbehoud**: wat je met apt installeert verdwijnt bij herstart, en root vraagt maatregelen |
| 3 | Docker of Podman gebruiken | **Alleen na een test** (Sysbox, Envbox, rootless Podman) |
| 4 | eigen kernel, systemd, kernelmodules | **Nee**, alleen een VM op een aparte GPU-node |

**Aanbevolen volgorde** (**A**, uitwerking in [hoofdstuk 3](03-opzet-en-testen.md)):

1. **Maak JupyterHub vrijer, zonder nieuw product.** Interne pakketindex voor pip en conda, een terminal, en een extra profiel met `sudo` zonder GPU ([voorbeeld 1](voorbeelden/01-jupyterhub-vrij-profiel.yaml)). Dat dekt laag 1 en een deel van laag 2.
2. **Test user namespaces** (`hostUsers: false`) met de twee testpods ([voorbeeld 2](voorbeelden/02-test-userns-cpu.yaml) en [3](voorbeelden/03-test-userns-gpu.yaml)). Daarmee is root in de pod op de node geen root. Het werkt volgens de documentatie voor pods zonder GPU. Voor pods met een GPU-slice spreken de bronnen elkaar tegen. Die test beslist ([hoofdstuk 1](01-vrijheid-en-grenzen.md#gebruik-met-een-gpu-de-bronnen-spreken-elkaar-tegen)).
3. **Docker in de werkplek (laag 3)** pas als de vraag blijft bestaan, en dan eerst op een testnode.
4. **Een echte VM (laag 4)** alleen op een aparte GPU-node, zie het [onderzoek naar KubeVirt](../2026-12-kubevirt-gpu/10-conclusie.md).

**Coder is niet gekozen:** de eigenaar vindt Coder te complex voor de meeste onderzoekers (2026-12-15). De onderzoekers werken nu met JupyterHub en willen in een omgeving met een GPU hun PyTorch-scripts kunnen draaien en trainen. Coder blijft een optie voor later, als toch SSH of een IDE op de eigen pc nodig is of onderzoekers meer dan één werkplek willen. Het draait de werkplekken als pods op hetzelfde cluster en kan per werkplek een MIG-slice vragen ([voorbeeld 4](voorbeelden/04-coder-template-gpu.tf)). Quota en groepen per gebruiker zitten in de betaalde Premium-versie; een Kubernetes-quota per namespace is het vangnet ([voorbeeld 5](voorbeelden/05-namespace-vrije-werkplekken.yaml)). De bevindingen over Coder staan in [hoofdstuk 2](02-opties.md#2-coder).

**Producten die niet passen:** Kasm (de sessies draaien op aparte Docker-hosts buiten Kubernetes) **G** [B16], Slinky/Slurm op Kubernetes (zwaar, MIG niet gedocumenteerd, wil meer dan één node) **G** [B15], Open OnDemand (HPC-portaal; de Kubernetes-pagina voor Jupyter noemt GPU en root niet) **G** [B17], Kata Containers (alleen hele GPU's) en gVisor (geen MIG) **G** [B9][B10].

```mermaid
flowchart TD
    A["Wat mist de onderzoeker?"] --> B{"Alleen eigen pakketten, terminal, IDE"}
    B -->|ja| C["JupyterHub vrijer maken (laag 1)"]
    B -->|"ook SSH of meer werkplekken"| D["Coder: niet gekozen, te complex voor de meeste onderzoekers"]
    A --> E{"Root of apt nodig"}
    E -->|"ja, zonder GPU"| F["Pod met root en hostUsers false (test T1)"]
    E -->|"ja, met GPU-slice"| G["Eerst test T2; zo niet: image laten bouwen"]
    A --> H{"Docker, systemd of eigen kernel"}
    H -->|Docker| I["Sysbox of Podman: alleen na test, niet op de GPU-node"]
    H -->|"systemd of kernel"| J["VM op een aparte GPU-node (KubeVirt)"]
```

## Scope en aannames

**Scope:** alternatieven en aanvullingen om onderzoekers een vrijere werkplek te geven op Kubernetes, met een deel van een GPU (MIG-slice), air-gapped, naast containers als vLLM. Niet onderzocht: prijzen van Premium-licenties, een beveiligingsaudit van de producten, prestaties.

**Aanname: overlap met een eerder onderzoek.** [Alternatieven voor KubeVirt](../2026-12-onderzoekswerkplek/README.md) vergeleek werkplekken (JupyterHub, Coder, Onyxia, Che, Kubeflow Notebooks) en koos JupyterHub. Volgens CLAUDE.md vul je een bestaand onderzoek aan, maar de eigenaar vroeg expliciet om een apart onderzoek. Dit onderzoek gaat daarom op één vraag dieper in: wat is er vrijer dan JupyterHub, en wat kost die vrijheid? Het verwerkt ook de KubeVirt-conclusie en voegt toe: user namespaces, Sysbox, Slurm op Kubernetes, Kasm en Open OnDemand.

**Aannames (kleine onduidelijkheden, zelf gekozen):**

1. "Vrijer" betekent vooral laag 1 en 2 (pakketten, terminal, `apt`, `sudo`). Is laag 3 of 4 echt nodig, dan verandert het advies voor die laag: zie de tabel hierboven.
2. Een klein aantal onderzoekers, op een of twee GPU-nodes met GPU's in MIG-slices die als `nvidia.com/mig-…` worden aangeboden. Onderzoekers gebruiken geen `kubectl`: alles moet via browser, SSH of een IDE.
3. Een gedeelde kernel tussen containers is voor nu acceptabel (antwoord van de eigenaar in een eerder onderzoek). Dat antwoord ging over notebooks zonder root. Of het ook geldt voor werkplekken met root is een nieuwe vraag ([risico's](#risicos-en-open-punten)).
4. Kubernetes op RKE2 met Ubuntu-nodes. De exacte versies zijn niet bekend; daarom is gekeken naar Kubernetes 1.33 t/m 1.37.
5. Air-gapped: de lezer heeft alleen toegang tot GitHub.

## Bevindingen

| Optie | Lagen | MIG-slice | Naast vLLM op dezelfde node | Oordeel |
|---|---|---|---|---|
| JupyterHub, uitgebreid met pakketindex en terminal | 1 | ja | ja | **Eerste stap** |
| JupyterHub-profiel met `sudo`, zonder GPU ([voorbeeld 1](voorbeelden/01-jupyterhub-vrij-profiel.yaml)) | 2 | nee (in dit profiel) | ja | Eerste stap, na test T1 |
| Pods met user namespaces (`hostUsers: false`) | 2, veiliger | zonder GPU ja; met GPU onzeker | ja | Testen (T1, T2) |
| Coder | 1, 2; 3 met extra | ja, via de template (niet getest) | ja | **Niet gekozen**: de eigenaar vindt het te complex voor de meeste onderzoekers. Optie voor later, als SSH of een IDE nodig is |
| Sysbox | 2, 3, deels 4 | onbewezen | alleen na test; kan de node-runtime beïnvloeden | Alleen als laag 3 echt nodig is |
| KubeVirt | 4 | hele GPU of vGPU, per node | nee: aparte node | Zie [onderzoek KubeVirt](../2026-12-kubevirt-gpu/10-conclusie.md) |
| Kata Containers, gVisor | 4 (Kata) | Kata alleen hele GPU's; gVisor geen MIG | nee | Past niet |
| Slinky (Slurm op Kubernetes) | HPC-stijl: SSH en `sbatch` | alleen hele GPU's gedocumenteerd | ja | Nu niet |
| Kasm Workspaces | desktops en browsersessies | sessies draaien buiten Kubernetes | nee | Past niet |
| Open OnDemand | portaal | niet genoemd | n.v.t. | Past niet als antwoord |
| Onyxia, Eclipse Che, Kubeflow Notebooks | zie [eerder onderzoek](../2026-12-onderzoekswerkplek/01-werkplekken.md) | | | Niet herhaald |

Per optie de onderbouwing in [hoofdstuk 2](02-opties.md). Drie bevindingen die de keuze bepalen:

- **Root in een pod bewaart niets.** Bestanden buiten een volume verdwijnen als de pod stopt. **G** [B4] `apt install` is in een pod dus tijdelijk, in een VM niet. Dat is het echte verschil in gebruik. Voor bibliotheken en compilers is conda of mamba in de home-map het antwoord. **A**
- **`hostUsers: false` maakt root ongevaarlijker, maar niet voor GPU-pods.** Standaard is het in Kubernetes 1.33 t/m 1.35 aan en vanaf 1.36 stabiel. **G** [B2] Met een GPU zegt de documentatie van de GPU Operator dat het niet wordt ondersteund **G** [B5], terwijl een issue meldt dat het met toolkit 1.20.1 werkte **G** [B6]. De operator levert standaard toolkit 1.20.2 **G** [B8], de versie die volgens dat issue breekt.
- **Coder past op het platform, maar de gratis versie kan niet per gebruiker begrenzen.** Quota, groepen en synchronisatie met de identity provider zijn Premium. **G** [B12]

## Wat je nodig hebt zonder internet

Alleen voor de aanbevolen route. De rijen over Coder (image, Helm-chart, PostgreSQL, Terraform-provider, code-server) zijn alleen nodig als je Coder later toch toevoegt. De exacte versie van de providers die Coder 2.40.1 verwacht, is niet gevonden; kies de versie die je in je mirror zet en pin die in de template.

| Onderdeel | Versie | Vindplaats |
|---|---|---|
| Jupyter-image met PyTorch (basis voor JupyterHub en Coder) | zie [Dockerfile](../2026-12-onderzoekswerkplek/voorbeelden/Dockerfile) | zelf bouwen buiten, daarna naar het interne register |
| Pakketindex voor pip en conda | n.v.t. | zie [air-gapped](../2026-12-onderzoekswerkplek/03-airgapped.md) |
| `jupyter-remote-desktop-proxy` (alleen als een desktop gewenst is) | 3.0.1 | PyPI; plus de pakketten uit de README (TigerVNC, XFCE) **G** [B20] |
| Coder (image) | v2.40.1 | `ghcr.io/coder/coder` **G** [B12] |
| Coder (Helm-chart) | 2.40.1 (de chartversie volgt de release, **A**) | Helm-repository `https://helm.coder.com/v2`, chart `coder-v2/coder` **G** [B12] |
| PostgreSQL voor Coder | niet vastgesteld | extern, zie [B12] |
| Terraform-provider `coder/coder` | v2.20.0 (nieuwste tag zonder `pre`) | GitHub-releases van `coder/terraform-provider-coder` |
| Terraform-provider `hashicorp/kubernetes` | v3.6.0 (nieuwste tag) | `releases.hashicorp.com`, zip voor linux_amd64 **G** [B12] |
| code-server (in het werkplek-image) | v4.150.0 (nieuwste tag) | GitHub-releases van `coder/code-server` |
| NVIDIA container toolkit (alleen nodig als test T2 een nieuwere versie vraagt) | v1.20.3 (operator-standaard: v1.20.2) | `toolkit.version` in de values van de GPU Operator **G** [B8]; het image-label met distributiesuffix is niet gecontroleerd |
| Sysbox (alleen als laag 3 echt nodig is) | v0.7.2, installer-image `sysbox-deploy-k8s:v0.7.1-0` | `registry.nestybox.com/nestybox/sysbox-deploy-k8s`, manifest `sysbox-k8s-manifests/sysbox-install.yaml` uit tag v0.7.2 **G** [B11] |

## Risico's en open punten

- **Root in een werkplek vergroot de schade bij een uitbraak.** Zonder user namespace is root in de pod ook root op de node, waar andere modellen en data van andere gebruikers staan. **A** De eigenaar heeft de gedeelde kernel alleen voor niet-root notebooks beoordeeld. Besluit nodig voor werkplekken met root, ook als de pod `hostUsers: false` krijgt en geen GPU heeft.
- **Het gedrag van `hostUsers: false` met een MIG-slice is onbekend.** Het enige issue dat laat zien dat het werkt, gebruikt een kaart zonder MIG. **G** [B6] Test T2.
- **De opslagklasse van de home-volumes moet idmap mounts ondersteunen.** NFS kan niet. **G** [B1] Is de home-volume op NFS, dan werken user namespaces niet voor die pods.
- **Versie van Kubernetes en runtime niet bekend.** RKE2 v1.33.13+rke2r2 bundelt containerd v2.2.6 **G** [B21], dus een recent RKE2 voldoet waarschijnlijk. **A** Sysbox ondersteunt alleen Kubernetes 1.32 t/m 1.35. **G** [B11]
- **Niet gevonden:** welke Terraform-providerversie Coder 2.40.1 verwacht; of Coder werkplekken automatisch kan stoppen bij inactiviteit (relevant om slices vrij te geven); hoe de Coder-CLI en VS Code Remote op een pc zonder internet worden geïnstalleerd; of de Terraform-provider voor Kubernetes `hostUsers` kent (nee in v3.6.0, **G** [B14]); of Sysbox met de GPU Operator en MIG werkt (alleen een regel in de changelog en een test, **G** [B11]).
- **Niet onderzocht:** code-server als onderdeel van JupyterLab, repository-naar-image-diensten (BinderHub, repo2docker), vCluster, Incus, VM's buiten Kubernetes (libvirt, Proxmox), en wat Coder Premium kost.
- **Een terminal in JupyterLab** is algemene kennis (**A**); niet in de gelezen bronnen gecontroleerd.

## Volgende stappen

1. Vraag de onderzoekers wat ze missen en deel het in bij de vier lagen. Dat bepaalt of stap 3 en 4 (Docker in de werkplek, een VM) nodig zijn.
2. Voer test T1 en T2 uit ([hoofdstuk 3](03-opzet-en-testen.md#tests-op-het-cluster)). Elke test is één pod.
3. Zet de interne pakketindex voor pip en conda neer (zie [air-gapped](../2026-12-onderzoekswerkplek/03-airgapped.md)) en voeg het profiel uit voorbeeld 1 toe als T1 slaagt.
4. Besluit of root in werkplekken acceptabel is, en zo ja: alleen zonder GPU, of ook met GPU na T2.

## Wijzigingen

| Datum | Wijziging |
|---|---|
| 2026-12-15 | Eerste versie. |
| 2026-12-16 | Opmerking van de eigenaar over Coder verwerkt: te complex voor de meeste onderzoekers. Wat veranderde: Coder is niet langer "tweede stap" in de aanbevolen volgorde maar een optie voor later; de stappen zijn hernummerd. Hoofdstuk 2 en 3 markeren de Coder-onderdelen als optioneel. De bevindingen over Coder (werking, vereisten, versies) en de overige aanbevelingen zijn niet veranderd. |
