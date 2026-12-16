# 3. Opzet en tests

Markering: **G** = gedocumenteerd (documentatie of broncode), **A** = afgeleid (eigen conclusie), **T** = getest op 2026-12-15 in een Linux-omgeving zonder cluster en zonder GPU. `[Bn]` verwijst naar [bronnen.md](bronnen.md). **Alle commando's in dit hoofdstuk zijn niet getest.**

## Opzet in stappen

```mermaid
flowchart TB
    H[("Home-volume per onderzoeker")]
    subgraph CPU["Node zonder GPU, als die er is"]
        R["Werkplek met root en hostUsers false, zonder GPU"]
        D["Docker in de werkplek (Sysbox), alleen na test"]
    end
    subgraph GPU["GPU-node met MIG-slices"]
        V["vLLM en andere modelservers"]
        J["JupyterHub-pods met GPU-slice, zonder root"]
        C["Coder-werkplekken met GPU-slice, zonder root (alleen als Coder later wordt gekozen)"]
    end
    subgraph VM["Aparte GPU-node"]
        K["KubeVirt-VM's met hele GPU of vGPU"]
    end
    H --- R
    H --- J
    H --- C
```

| Stap | Wat | Voorwaarde | Lagen |
|---|---|---|---|
| 0 | Onderzoekers vragen wat ze missen | geen | bepaalt de rest |
| 1 | Interne pakketindex voor pip en conda; terminal; eventueel desktop | zie [air-gapped](../2026-12-onderzoekswerkplek/03-airgapped.md) | 1 |
| 2 | Tests T1 en T2 | testnamespace | bepaalt of root veilig kan |
| 3 | Profiel met `sudo`, zonder GPU ([voorbeeld 1](voorbeelden/01-jupyterhub-vrij-profiel.yaml)) | T1 geslaagd; besluit over `baseline` | 2 |
| 4 | Coder in een eigen namespace ([voorbeeld 4](voorbeelden/04-coder-template-gpu.tf) en [5](voorbeelden/05-namespace-vrije-werkplekken.yaml)). **Niet gekozen** (de eigenaar vindt het te complex); alleen als het later toch nodig is | stap 1 volstaat niet; wildcard-DNS en certificaat; externe database | 1, 2 |
| 5 | Docker in de werkplek (Sysbox) | de vraag blijft; testnode | 3 |
| 6 | VM's op een aparte GPU-node | zie [onderzoek KubeVirt](../2026-12-kubevirt-gpu/10-conclusie.md) | 4 |

## Pod Security en plaatsing

- **JupyterHub-namespace.** Het vrije profiel past niet in `restricted` (sudo vraagt de standaard-capabilities en rechten verhogen). **A** Twee wegen: de hele namespace op `baseline` zetten (eenvoudig, minder streng voor de GPU-profielen), of de root-werkplekken in een andere namespace zetten. Of KubeSpawner per profiel een andere namespace kan gebruiken, is niet onderzocht.
- **Waarschuwing: de namespace van `restricted` naar `baseline` zetten verruimt rechten.** Pods die niet aan `restricted` voldoen worden dan toegelaten, voor iedereen die in die namespace pods mag maken. Terugdraaien: `kubectl label namespace <namespace-jupyterhub> pod-security.kubernetes.io/enforce=restricted --overwrite`. Begin met `pod-security.kubernetes.io/warn=baseline`, dat alleen waarschuwt.
- **Coder-namespace.** Voorbeeld 5 zet `baseline` af te dwingen en waarschuwt voor alles dat niet `restricted` is. Het Coder-voorbeeld (voorbeeld 4) voldoet zelf aan `restricted`. **T**
- **Plaatsing.** Een werkplek met root hoort niet naast de modellen en data van andere gebruikers. Bestaat er een node zonder GPU, zet de root-werkplekken daar (met `nodeSelector` of een taint). **A** Bestaat die niet, dan is `hostUsers: false` de belangrijkste bescherming; daarom is T1 de eerste test.
- **Quota.** Een `ResourceQuota` op `requests.nvidia.com/mig-…` begrenst het totaal aan slices voor de namespace. **G** [B4] Zet het ook voor de JupyterHub-namespace als daar een tweede groep pods bij komt.

## Tests op het cluster

Doe de tests in een testnamespace. Vervang de plaatshouders tussen `< >`. Elke test maakt of verandert alleen wat erbij staat, en heeft een manier om terug te draaien.

| Test | Vraag | Uitkomst die slagen betekent |
|---|---|---|
| T1 | Werken user namespaces op dit cluster, met de opslagklasse van de home-volumes? | Pod start; `uid=0(root)`; `uid_map` toont een andere startwaarde dan 0 |
| T2 | Werkt `hostUsers: false` samen met een MIG-slice? | `nvidia-smi -L` toont de slice |
| T3 | Start het profiel met `sudo`, en werkt `sudo`? | `id` geeft de notebookgebruiker, `sudo id` geeft root |
| T4 | Kan dezelfde home-volume worden gebruikt door het profiel met root en het GPU-profiel? | Bestanden die in het ene profiel zijn gemaakt, zijn in het andere leesbaar en schrijfbaar |
| T5 | Start een Coder-werkplek met een slice, offline? | Pod draait, agent verbindt, `nvidia-smi -L` toont één slice |
| T6 | Houdt de quota het totaal aan slices binnen de grens? | De derde werkplek met een slice komt niet op |
| T7 (optioneel) | Werkt Docker en een MIG-slice in een Sysbox-pod? | `docker run` werkt, `nvidia-smi -L` toont de slice |

### T1: user namespaces zonder GPU

```bash
kubectl apply -f voorbeelden/02-test-userns-cpu.yaml
kubectl -n <test-namespace> wait --for=condition=Ready pod/test-userns-cpu --timeout=120s
kubectl -n <test-namespace> logs test-userns-cpu
kubectl -n <test-namespace> describe pod test-userns-cpu   # alleen bij een fout
kubectl delete -f voorbeelden/02-test-userns-cpu.yaml      # verwijdert ook de testvolume en de gegevens daarin
```

Verwacht in de logs: `uid=0(root)`, een `uid_map` met een grote tweede waarde, en een bestand `proef` met eigenaar 0:0. **A** Het hoort ook te werken zonder `hostUsers: false` (dan is de tweede waarde 0). Een melding over `MOUNT_ATTR_IDMAP` betekent dat het bestandssysteem van een volume geen idmap mounts kent, zoals NFS. **G** [B1] Start de pod niet en staat die melding er niet, dan zijn een kernel onder 6.3 of een runtime onder containerd 2.0 de eerste verdachten. **A**

### T2: user namespaces met een MIG-slice

```bash
kubectl apply -f voorbeelden/03-test-userns-gpu.yaml
kubectl -n <test-namespace> logs test-userns-gpu
kubectl delete -f voorbeelden/03-test-userns-gpu.yaml
```

Noteer bij de uitkomst de versie van de container toolkit (het image van de toolkit-DaemonSet in de namespace van de GPU Operator), van het stuurprogramma, containerd en runc. Zonder die versies is de uitkomst niet te vergelijken met [issue 2226](https://github.com/NVIDIA/nvidia-container-toolkit/issues/2226).

Mislukt T2 met de standaardtoolkit v1.20.2 en een melding over `MOUNT_ATTR_IDMAP` op `/dev/null`, dan is dat het bekende probleem **G** [B6]. De oplossing is toolkit 1.20.3 of nieuwer **G** [B7]:

```bash
# NIET GETEST. Pas het image-label aan op wat in je register staat.
helm upgrade gpu-operator <chart> -n <namespace-gpu-operator> --reuse-values --set toolkit.version=v1.20.3
```

**Waarschuwing:** hiermee herstart de operator de toolkit op de GPU-nodes. Pods die op dat moment starten, kunnen falen; doe het buiten werktijd. Terugdraaien: dezelfde opdracht met de vorige waarde (`v1.20.2`). Niet gecontroleerd: of NVIDIA toolkit 1.20.3 in combinatie met operator v26.7.3 ondersteunt, en welk image-label (met distributiesuffix) er bij hoort. **Niet gevonden.**

Slaagt T2: dan kan root-vrijheid ook in een GPU-werkplek, als de eigenaar dat wil ([risico's](README.md#risicos-en-open-punten)). Faalt T2: GPU-werkplekken zonder root, en [bouwen zonder GPU, draaien met GPU](01-vrijheid-en-grenzen.md#bouwen-zonder-gpu-draaien-met-gpu-voorstel).

### T3 en T4: het profiel met sudo

1. Zet de namespace van JupyterHub op `warn=baseline` en daarna, als alles klopt, op `enforce=baseline` (zie de waarschuwing hierboven).
2. Voeg het profiel uit [voorbeeld 1](voorbeelden/01-jupyterhub-vrij-profiel.yaml) toe aan `singleuser.profileList` en voer `helm upgrade` uit voor JupyterHub. De hub herstart; draaiende notebooks blijven staan. **A**
3. Start het profiel als testgebruiker en voer in de terminal uit:

```bash
id                          # verwacht: de notebookgebruiker (standaard uid 1000), niet root
sudo id                     # verwacht: uid=0(root)
cat /proc/self/uid_map      # verwacht: tweede kolom niet 0 (user namespace actief)
touch ~/proef-vrij && ls -ln ~/proef-vrij
```

4. Stop de server, start het profiel "GPU klein" en controleer dat `~/proef-vrij` bestaat en dat je erin kunt schrijven (T4).

### T5 en T6: Coder

Deze tests zijn alleen nodig als Coder later toch wordt gekozen; de eigenaar vindt Coder te complex voor de meeste onderzoekers (2026-12-15).

1. Bouw het Coder-image met de providers erin of zet een Terraform-mirror neer, volgens de [handleiding voor air-gapped installaties](https://github.com/coder/coder/blob/v2.40.1/docs/install/prepare/airgap.md) **G** [B12]. Installeer de chart `coder-v2/coder` met een externe PostgreSQL.
2. Maak de namespace en quota uit [voorbeeld 5](voorbeelden/05-namespace-vrije-werkplekken.yaml) en voeg [voorbeeld 4](voorbeelden/04-coder-template-gpu.tf) toe als template.
3. Maak een werkplek zonder GPU en een met "GPU klein". Controleer in de laatste `nvidia-smi -L`.
4. Zet de quota op twee slices en maak er drie (T6): de derde pod kan niet worden gemaakt. In de template staat `wait_for_rollout = false`, dus Terraform meldt dan waarschijnlijk toch "gelukt" en de werkplek toont een agent die niet verbindt. **A** Controleer met `kubectl -n vrije-werkplekken describe resourcequota gpu-slices` en de events van de Deployment. Overweeg of dat gedrag voor onderzoekers acceptabel is.
5. Opruimen: werkplekken verwijderen via Coder; de namespace met `kubectl delete namespace vrije-werkplekken` (verwijdert ook de home-volumes en alles daarin).

### T7: Sysbox (optioneel)

Alleen op een testnode, nooit op een node met modelservers. Zie [hoofdstuk 2](02-opties.md#4-sysbox-docker-en-systemd-in-een-pod) voor de eisen.

```bash
# NIET GETEST. Manifest uit tag v0.7.2 van het project (sysbox-k8s-manifests/sysbox-install.yaml), eerst zelf nalezen.
kubectl label nodes <node-naam> sysbox-install=yes
kubectl apply -f sysbox-install.yaml
```

**Waarschuwing:** bij containerd onder 2.0.5 installeert Sysbox ook CRI-O en herstart de kubelet; alle pods op die node worden dan gestopt en opnieuw gemaakt. **G** [B11] Controleer eerst de containerd-versie van de node. Terugdraaien: `sysbox-uninstall.yaml` uit dezelfde map van het project en het label `sysbox-install` van de node halen. **G** [B11] Maak daarna een pod met `runtimeClassName: sysbox-runc` en `hostUsers: false` (voorbeeld in de documentatie van Sysbox) en probeer `docker run`, en daarna een pod met een slice.

## Wat de uitkomsten betekenen

| Uitkomst | Gevolg |
|---|---|
| T1 slaagt, T2 slaagt | Root-werkplekken kunnen ook met een GPU-slice, na besluit van de eigenaar |
| T1 slaagt, T2 faalt | Root alleen zonder GPU; GPU-werkplekken zonder root; bouwen zonder GPU, draaien met GPU |
| T1 faalt | Root-werkplekken zonder user namespace zijn echte root op de node: alleen op een node zonder GPU en data van anderen, of niet doen. Zoek de oorzaak (kernel, runtime, NFS) |
| T5 en T6 slagen | Coder kan, als de eigenaar het later toch wil |
| T7 slaagt | Docker in de werkplek kan op een aparte node; met GPU pas als de slice in de pod zichtbaar is |
