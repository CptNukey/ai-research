# 2. De opties een voor een

Markering: **G** = gedocumenteerd (documentatie of broncode), **A** = afgeleid (eigen conclusie), **T** = getest op 2026-12-15 in een Linux-omgeving zonder cluster en zonder GPU. `[Bn]` verwijst naar [bronnen.md](bronnen.md). Over de lagen 1 t/m 4: zie [hoofdstuk 1](01-vrijheid-en-grenzen.md).

## 1. JupyterHub uitbreiden (geen nieuw product)

**Laag 1.** Pakketten komen uit een interne index, via `PIP_INDEX_URL` en een conda-kanaal op de eigen mirror. De opzet staat in [air-gapped](../2026-12-onderzoekswerkplek/03-airgapped.md). Een terminal in JupyterLab is algemene kennis **A**; niet in de gelezen bronnen gecontroleerd.

**Een desktop of IDE in de browser.** `jupyter-remote-desktop-proxy` 3.0.1 draait een Linux-desktop (XFCE) op de notebookserver en toont die via VNC in de browser. Het image heeft er een VNC-server (TigerVNC of TurboVNC) en de desktop-pakketten voor nodig; de README noemt de lijst voor Ubuntu 24.04. **G** [B20] De README start het image met `seccomp=unconfined`. Of dat in een pod met het profiel `RuntimeDefault` nodig is, staat er niet in. **Niet gevonden.** Code-server als onderdeel van JupyterLab is niet onderzocht.

**Laag 2: een profiel met sudo** ([voorbeeld 1](voorbeelden/01-jupyterhub-vrij-profiel.yaml)). Zo werkt het in de docker-stacks-images **G** [B18]:

- Met `GRANT_SUDO=yes` krijgt de notebookgebruiker `sudo` zonder wachtwoord. Dat werkt alleen als de container als root start. De documentatie waarschuwt dat je dit alleen aanzet voor gebruikers die je vertrouwt, of op een geïsoleerde host.
- Het startscript draait als root, past de gebruiker aan (`NB_UID`, standaard 1000), voert hooks in `before-notebook.d` uit als root, en start daarna de notebookserver als die gebruiker.
- Voor `sudo` in de notebooksessie zelf moet de pod rechten mogen verhogen (`allowPrivilegeEscalation: true`) en de standaard-capabilities houden. **A** Daarom past dit niet in een `restricted`-namespace.

**Let op bij KubeSpawner 7.1.0:** een `kubespawner_override` voegt woordenboeken samen met de configuratie van de hub, in plaats van ze te vervangen. **G** [B19] Staat in de hub-configuratie `runAsNonRoot: true` en `drop: ["ALL"]` (zoals in het [eerdere voorbeeld](../2026-12-onderzoekswerkplek/voorbeelden/jupyterhub-values.yaml)), dan blijft dat in het vrije profiel staan tenzij je het overschrijft. Het voorbeeld doet dat. **T** Zonder overschrijven weigert de kubelet een pod die als root start met `runAsNonRoot: true`. **A**

**Wat er getest is (T):** het pod-manifest dat de chart 4.4.5 en KubeSpawner 7.1.0 maken uit voorbeeld 1 is geldig voor de schema's van Kubernetes 1.35, 1.36 en 1.37, heeft `hostUsers: false`, vraagt geen GPU, en voldoet aan de regels van Pod Security `baseline` voor capabilities, host-namespaces, privileged, hostPath en seccomp. Niet op een cluster geprobeerd.

**Wat het niet geeft:** SSH, een IDE op de eigen pc, en meerdere werkplekken per persoon. Alle profielen van één gebruiker gebruiken dezelfde home-volume: in de gerenderde pods van het voorbeeld verwijzen ze allemaal naar dezelfde claim. **T**

**Oordeel:** de eerste stap. Geen nieuw product, dezelfde slices, dezelfde inlog.

## 2. Coder

**Oordeel van de eigenaar (2026-12-15):** te complex voor de meeste onderzoekers. Coder staat daarom niet in het aanbevolen pad. De bevindingen hieronder blijven staan voor het geval de vraag naar SSH of een IDE op de eigen pc blijft.

Coder (v2.40.1) maakt werkplekken uit Terraform-templates. De voorbeeldtemplate voor Kubernetes maakt een Deployment met één pod en een volume claim voor de home-map; de pod draait als gebruiker 1000 zonder root. **G** [B12] Voor onderzoekers betekent dat: een werkplek in de browser, met SSH en een IDE op de eigen pc, zonder `kubectl`. Coder maakt de pods, niet de onderzoeker.

**GPU-slice.** De template zet de resource (`nvidia.com/mig-…`) in de limieten van de pod, precies zoals de JupyterHub-profielen ([voorbeeld 4](voorbeelden/04-coder-template-gpu.tf), niet getest, alleen de syntaxis is gecontroleerd **T**). In de documentatie van Coder staat geen pagina over GPU's op Kubernetes. **Niet gevonden.**

**Air-gapped** **G** [B12]:

- Terraform en de providers moeten via een mirror of in het Coder-image beschikbaar zijn; Coder haalt ze anders van het internet.
- De database is een externe PostgreSQL; een PostgreSQL in het cluster noemt de documentatie alleen voor een proef.
- Telemetrie en de controle op updates moeten uit; de licentie wordt lokaal gecontroleerd, een proeflicentie vraagt internet.
- Code-server, extensies en JetBrains-downloads mislukken zonder internet: neem ze op in het image.
- De init-script van de werkplek haalt bij elke start de agent op van de Coder-server. Het image heeft `curl`, `wget` of `busybox` nodig, en de CA van de organisatie als het certificaat intern is.
- Poorten doorsturen via het dashboard en apps op een subdomein vragen een wildcard-toegangs-URL (`CODER_WILDCARD_ACCESS_URL`): een DNS-record en een certificaat voor `*.<domein>`. Zodra die er is, raadt de documentatie aan apps op een pad uit te zetten. Voorbeeld 4 gebruikt, zoals het voorbeeld van Coder zelf, een app op een pad (`subdomain = false`); pas dat aan als je de wildcard-URL instelt.

**Licentie en functies.** De kern is AGPL. **G** [B13] Groepen, synchronisatie met de identity provider (IdP sync), quota en eigen rollen zijn Premium. **G** [B12] Inloggen met OpenID Connect staat in de documentatie zonder Premium-label. **G** [B12] Gevolgen **A**:

- Je kunt niet per gebruiker begrenzen hoeveel slices iemand mag nemen, en niet per groep bepalen wie welke template mag gebruiken.
- Een Kubernetes-`ResourceQuota` op de namespace begrenst het totaal voor alle werkplekken samen, en dat is genoeg om te voorkomen dat vLLM slices tekortkomt ([voorbeeld 5](voorbeelden/05-namespace-vrije-werkplekken.yaml), **T** op geldigheid). Voor uitgebreide resources telt alleen het voorvoegsel `requests.`. **G** [B4]
- Wie een werkplek met een slice laat staan, houdt de slice vast. Of Coder werkplekken automatisch stopt bij inactiviteit is niet onderzocht en niet gevonden in wat is gelezen.

**Root en Docker in een Coder-werkplek** **G** [B12]: de documentatie noemt vier manieren. Sysbox via een `RuntimeClass` (zie hieronder). Envbox, waarvan de buitenste container privileged moet zijn. Rootless Podman, dat een FUSE-device plugin of native overlay nodig heeft en geen eigen runtime. Een privileged hulpcontainer, waarbij de werkplek kan uitbreken naar root. De derde is het minst ingrijpend; de tweede en de vierde horen niet op een node met andere gebruikers. **A**

**User namespaces vanuit een template.** De Terraform-provider voor Kubernetes (v3.6.0) heeft geen veld `host_users` in het pod-schema. **G** [B14] Om `hostUsers: false` te zetten is dus een ander resourcetype nodig (bijvoorbeeld `kubernetes_manifest`), of een versie van de provider die het veld wel kent. Niet onderzocht.

**Oordeel:** de beste kandidaat als onderzoekers SSH, een IDE op de eigen pc of meerdere werkplekken willen. Het is een extra component met eigen database en Terraform-keten. Voor een klein aantal onderzoekers is dat pas de moeite als stap 1 niet volstaat. **A** Niet gekozen: de eigenaar vindt Coder te complex voor de meeste onderzoekers (2026-12-15).

## 3. Pods met user namespaces

Dit is een bouwsteen, geen product: zie [hoofdstuk 1](01-vrijheid-en-grenzen.md#root-in-een-pod-twee-soorten). Alle tests staan in [hoofdstuk 3](03-opzet-en-testen.md#tests-op-het-cluster).

## 4. Sysbox (Docker en systemd in een pod)

Sysbox (v0.7.2) is een runtime voor "systeemcontainers": containers waarin systemd, Docker of zelfs Kubernetes draait, afgeschermd met user namespaces. Het is sinds 2022 van Docker; de community-versie is gratis. **G** [B11]

- **Installatie:** een DaemonSet (`sysbox-deploy-k8s`) op nodes met het label `sysbox-install=yes`. Het manifest uit tag v0.7.2 verwijst naar het image `registry.nestybox.com/nestybox/sysbox-deploy-k8s:v0.7.1-0`. **G** [B11]
- **Containerd:** vanaf containerd 2.0.5 blijft de bestaande runtime. Bij lagere versies installeert Sysbox ook CRI-O, herstart de kubelet en worden alle pods op die node gestopt en opnieuw gemaakt. Containerd 2.0.1 t/m 2.0.4 heeft een fout met alternatieve runtimes. **G** [B11]
- **Ondersteund:** Kubernetes 1.32 t/m 1.35; nodes met Ubuntu Noble, Jammy, Focal of Bionic. RKE2 staat in de lijst met geteste distributies (op Ubuntu Focal). **G** [B11] Nieuwere Kubernetes-versies zijn niet ondersteund.
- **Beperkingen:** geen privileged-pods en geen `hostNetwork`, `hostIPC` of `hostPID`; `mknod` en `insmod` werken niet; apparaten van de host verschijnen als `nobody:nogroup` en zijn dan alleen bruikbaar als iedereen ze mag lezen en schrijven. **G** [B11]
- **GPU:** de changelog van 0.7.2 noemt "device-passthrough (GPU en VPN)" en er is één test met `/dev/nvidia1`. Over de GPU Operator, CDI of MIG staat niets in de gelezen documentatie. **G** [B11] Of een MIG-slice in een Sysbox-pod werkt, is dus onbewezen. **A**

**Oordeel:** alleen als laag 3 (Docker in de werkplek) echt nodig is, en dan eerst op een testnode. Niet op een GPU-node met modelservers: een installatie kan, afhankelijk van de containerd-versie, de kubelet herstarten. **A**

## 5. KubeVirt, Kata Containers en gVisor

Zie [hoofdstuk 1](01-vrijheid-en-grenzen.md#waarom-kubevirt-hier-niet-past). Kort: KubeVirt past alleen op een aparte GPU-node; Kata geeft alleen hele GPU's door **G** [B9]; gVisor kent geen MIG **G** [B10].

## 6. Slinky: Slurm op Kubernetes

Slinky (`slurm-operator` v1.3.0) draait een Slurm-cluster in Kubernetes: login-pods met SSH, `slurmd`-pods (NodeSets) en `sbatch`. Er is een handleiding om Jupyter via `sbatch` te starten. **G** [B15]

- **GPU:** de documentatie beschrijft alleen hele GPU's (`nvidia.com/gpu: N`, `AutoDetect=nvidia`). MIG staat er niet in. **G** [B15]
- **Eisen:** het cluster hoort uit meer dan één node te bestaan; de images komen van SchedMD (Slurm 26.05 op Rocky Linux 9). **G** [B15]
- **Voor de onderzoeker:** dit is de klassieke HPC-ervaring (SSH, wachtrij, `sbatch`). Dat vraagt kennis van Slurm in plaats van `kubectl`; voor wie `kubectl` al te ingewikkeld vindt, is dat geen winst. **A**

**Oordeel:** nu niet. Interessant als er later meer nodes komen en een wachtrij voor langlopend werk gewenst is, maar MIG is niet gedocumenteerd. **A**

## 7. Kasm Workspaces

Kasm Workspaces (documentatie 1.19.0) levert desktops en browsers in de browser. De Helm-chart zet alleen de besturingslaag in Kubernetes (API, manager, proxy's). De sessies draaien op **Agents**: gewone Docker-hosts buiten Kubernetes, die niet in de chart zitten. **G** [B16] De documentatie over deze opties noemt GPU of MIG niet; de aankondiging van versie 1.19 (van de leverancier) zegt dat MIG-slices aan containersessies kunnen worden toegewezen. **G** [B16] De licentie is niet onderzocht.

**Oordeel:** past niet. De sessies draaien buiten het cluster, dus de slices die de GPU Operator aanbiedt zijn er niet mee te gebruiken zonder een tweede platform. **A**

## 8. Open OnDemand

Open OnDemand (documentatie 4.2) is een portaal voor HPC-clusters waarmee je interactieve apps (Jupyter, RStudio, een desktop) start als batchtaken. Voor Kubernetes bestaat een voorbeeld van een Jupyter-app: de gebruikersnaam, uid en home-map komen uit het portaal, en een init-container maakt een wachtwoord. GPU en root komen in die pagina niet voor. **G** [B17] Een presentatie van het Ohio Supercomputer Center uit 2021 zegt dat het ook GPU-resources van Kubernetes kan aanvragen (alleen een fragment gelezen). **G** [B17]

**Oordeel:** past niet als antwoord op "vrijer". Het vervangt het portaal en voegt geen vrijheid toe. **A**

## 9. Eerder onderzocht

Onyxia, Eclipse Che en Kubeflow Notebooks staan in het [eerdere onderzoek](../2026-12-onderzoekswerkplek/01-werkplekken.md) **G** [B24]. Dit onderzoek herhaalt dat niet.

## 10. Niet onderzocht

Code-server als onderdeel van JupyterLab, BinderHub en repo2docker (images bouwen uit een repository), vCluster (een virtueel cluster per gebruiker; past niet bij gebruikers zonder `kubectl`), Incus, VM's buiten Kubernetes (libvirt, Proxmox) op een aparte GPU-server, en wat Coder Premium kost.
