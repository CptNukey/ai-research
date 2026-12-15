# Kueue: wachtrij en quota voor GPU-werk op Kubernetes

**Status:** afgerond
**Laatst bijgewerkt:** 2026-12-15
**Versies:** Kueue v0.21.1 (API `kueue.x-k8s.io/v1beta2`), Kubernetes 1.35 of nieuwer, Zero to JupyterHub 4.4.5, KubeSpawner 7.1.0

Markering: **G** = gedocumenteerd (documentatie of broncode), **A** = afgeleid (eigen conclusie), **T** = getest op 2026-12-15 in een Linux-omgeving **zonder cluster en zonder GPU**. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Niets in dit onderzoek is op een cluster of GPU getest.** Met **T** is alleen bedoeld: de voorbeeldbestanden zijn gecontroleerd tegen de CRD's van Kueue v0.21.1, het values-schema van Zero to JupyterHub 4.4.5 en de API-schema's van Kubernetes 1.35 tot en met 1.37.

## Vraag

Kueue komt vaak voorbij. De vragen:

1. Wat is het?
2. Waarvoor kun je het gebruiken?
3. Hoe werkt het?
4. Is het iets voor een AI-opzet op een GPU-server met JupyterHub (met CUDA), een LLM-server zoals vLLM, een chat-webinterface, OCR en vergelijkbare diensten? De server heeft vier GPU's in MIG-slices en zeven gebruikers (niet allemaal tegelijk actief), met enkele langlopende processen in notebooks.
5. Zorgt het ervoor dat iemand die een GPU wil gebruiken in een wachtrij komt?

## Antwoord en advies

**Kueue is een wachtrij- en quotasysteem voor Kubernetes, geen scheduler. Voor vier GPU's en zeven gebruikers is het nog niet nodig. Het wordt nuttig zodra de langlopende processen uit de notebooks als Job draaien en Jobs vaak op een vrije slice moeten wachten. Vaste diensten en notebooks horen buiten Kueue. Een GPU-aanvraag komt alleen in de wachtrij als hij via Kueue loopt.**

| Vraag | Antwoord |
|---|---|
| 1. Wat is het? | Een controller van het project `kubernetes-sigs` die per workload beslist: wachten, toelaten of verdringen. De kube-scheduler blijft de nodes kiezen **G** [B1] |
| 2. Waarvoor? | Beperkte capaciteit (GPU-slices, CPU, geheugen) verdelen over teams en soorten werk, met quota per team, lenen en uitlenen, prioriteit en verdringen. Het sterkst bij batchwerk zoals trainen **G** [B1][B2] |
| 3. Hoe? | Een gebruiker zet het label `kueue.x-k8s.io/queue-name`. Kueue houdt de Job of pod vast, maakt een `Workload`, kijkt of er quota is in de `ClusterQueue`, en laat toe zodra het past. Volgorde: prioriteit, dan aanmaaktijd. Daarna plaatst de kube-scheduler de pods **G** [B2][B3]. Zie [hoofdstuk 1](01-werking.md) |
| 4. Voor deze opzet? | **Nog niet nodig** **A**: zeven gebruikers passen tegelijk op vier GPU's (hoofdstuk 2.1). Vaste diensten (modelserver, chat-webinterface, OCR-service) en notebooks: **buiten Kueue**. Langlopende processen uit notebooks, trainen, OCR in bulk: **als Job, en dan met Kueue zodra Jobs vaak wachten**. Zie [hoofdstuk 2](02-geschikt-voor-onze-setup.md) |
| 5. Komt GPU-gebruik in de wachtrij? | **Ja, maar alleen** als het soort workload ondersteund is, de namespace door Kueue wordt beheerd, het label is gezet (of er een LocalQueue `default` is) en elke resource in de ClusterQueue staat. Anders gaat de pod rechtstreeks naar de scheduler **G** [B3][B4][B6] |

### Advies, in deze volgorde

1. **Maak een vaste MIG-indeling per doel** en meet een paar weken het gebruik: kleine slices voor notebooks, grotere voor lange runs, vaste slices voor de diensten **A**. Zie [gpu-opsplitsen](../2026-12-gpu-opsplitsen/README.md#welke-maat) [B14].
2. **Haal de langlopende processen uit de notebooks** en draai ze als Kubernetes Job met checkpoints ([voorbeeld 07](voorbeelden/07-batchjob.yaml)). Een proces in een notebook is weg zodra de server stopt, en bij verdringen **A**.
3. **Voeg Kueue pas toe als Jobs regelmatig moeten wachten.** Installeer het eerst op een testcluster met één ClusterQueue ([voorbeeld 01](voorbeelden/01-queues.yaml)). Het risico is klein: een verdrongen Job begint opnieuw vanaf zijn checkpoint **A**.
4. **Houd de vaste diensten en de notebooks buiten Kueue.** Maak de quota van Kueue kleiner met wat die gebruiken, want Kueue weet daar niets van **A**. Wil je notebooks later toch in de wachtrij, doorloop dan het testplan in [hoofdstuk 2.6](02-geschikt-voor-onze-setup.md#26-wat-je-eerst-test) ([voorbeeld 06](voorbeelden/06-jupyterhub-values.yaml)).
5. **Beheer zo weinig namespaces als kan** (opt-in met een label). De Pod-webhook staat op `Fail`: valt Kueue uit, dan kunnen in beheerde namespaces geen pods worden aangemaakt **G** [B7].

**Wat het kost:** een extra onderdeel om te beheren (controller, webhooks, CRD's), en gebruikers moeten een label zetten of in een namespace met een `default`-queue werken. **Wat het oplevert:** een wachtrij in plaats van een foutmelding of een `Pending`-pod zonder volgorde, quota per team, en prioriteit **A**.

## Scope en aannames

- **De opzet** (opgegeven door de eigenaar op 2026-12-15) is één GPU-server met vier GPU's die met MIG in slices zijn verdeeld, met JupyterHub, een LLM-server, een chat-webinterface en OCR. Er zijn zeven gebruikers, niet allemaal tegelijk actief, en enkele langlopende processen draaien in notebooks. Niet bekend: de MIG-indeling, hoe lang "langlopend" is en de Kubernetes-versie. Ik ben uitgegaan van H200-GPU's (zoals in de eerdere onderzoeken) en van Kubernetes 1.35 of nieuwer; zo niet, dan is Kueue v0.21.1 niet officieel ondersteund **G** [B5].
- **Alleen Kueue** is onderzocht. Volcano en Apache YuniKorn niet. De GPU-scheduler KAI staat in [gpu-opsplitsen](../2026-12-gpu-opsplitsen/02-andere-methodes.md) [B14].
- **GPU-slices** worden door de NVIDIA GPU Operator aangeboden als extended resources, zoals `nvidia.com/mig-1g.18gb`. De namen in de voorbeelden zijn voorbeelden **A** [B14].
- Dit onderzoek vult de eerdere verwijzingen naar Kueue aan: [onderzoekswerkplek](../2026-12-onderzoekswerkplek/02-trainen-en-gebruiken.md) gebruikt Kueue voor Jobs, en [gpu-opsplitsen](../2026-12-gpu-opsplitsen/04-beheer.md) noemt het "niet uitgewerkt" [B14].
- Niets is op een cluster getest.

## Bevindingen

| Nr | Bevinding | Markering | Hoofdstuk |
|---|---|---|---|
| 1 | Kueue vervangt de kube-scheduler niet. Het bepaalt alleen wanneer een workload mag starten | **G** [B1] | [1.1](01-werking.md#11-wat-kueue-wel-en-niet-doet) |
| 2 | De nieuwste versie is v0.21.1 (tag van 2026-12-10). De API `v1beta1` bestaat sinds v0.20 niet meer | **G** [B9][B15] | [1.2](01-werking.md#12-de-objecten) |
| 3 | Kubernetes 1.35 of nieuwer wordt officieel ondersteund | **G** [B5] | [3.1](03-installatie-en-beheer.md#31-wat-je-nodig-hebt) |
| 4 | Volgorde in de wachtrij: prioriteit, dan aanmaaktijd. Standaard `BestEffortFIFO` | **G** [B2] | [1.5](01-werking.md#15-volgorde-en-eerlijkheid) |
| 5 | Ondersteund onder meer: Job, Pod, Deployment, StatefulSet, JobSet, Ray. Een Deployment wordt per pod toegelaten | **G** [B1][B3] | [1.9](01-werking.md#19-welke-workloads) |
| 6 | Verdringen stopt een Job. Een losse pod wordt verwijderd | **G** [B2][B3] | [1.6](01-werking.md#16-verdringen-preemption) |
| 7 | Kueue ziet alleen workloads met het label in een beheerde namespace; zonder label worden ze genegeerd | **G** [B4][B6] | [1.7](01-werking.md#17-wat-kueue-tegenhoudt-en-wat-niet) |
| 8 | Een resource die niet in de ClusterQueue staat, blokkeert standaard de workload. `IgnoreUndeclared` laat andere GPU-resources ongeteld door | **G** [B4][B6], gevolg **A** | [1.4](01-werking.md#14-quota) |
| 9 | Een GPU-slice is voor Kueue een gewone resource met een quota | **A** [B2][B4] | [1.4](01-werking.md#14-quota) |
| 10 | Zonder Kueue weigert een `ResourceQuota` het aanmaken (HTTP 403). De scheduler laat een pod zonder plek `Pending` | **G** [B12][B13] | [2.2](02-geschikt-voor-onze-setup.md#22-wat-je-zonder-kueue-al-hebt) |
| 11 | De Pod-webhook van Kueue heeft `failurePolicy: Fail`; bij Helm is de selector gelijk aan `managedJobsNamespaceSelector` | **G** [B7] | [2.5](02-geschikt-voor-onze-setup.md#25-beheerlast-en-risicos) |
| 12 | `waitForPodsReady` staat sinds v0.19 standaard aan met 30 minuten | **G** [B4]; voor losse pods **A** [B6] | [1.7](01-werking.md#17-wat-kueue-tegenhoudt-en-wat-niet) |
| 13 | KubeSpawner wacht tot de pod `Running` is; `startTimeout` is bij Zero to JupyterHub 4.4.5 standaard 300 seconden | **G** [B10][B11] | [2.4](02-geschikt-voor-onze-setup.md#24-notebooks-onder-kueue) |
| 14 | JupyterHub en KubeSpawner hebben geen Kueue-integratie en de Kueue-documentatie noemt notebooks niet | **G** [B2][B3][B4][B5][B11] | [1.8](01-werking.md#18-zichtbaarheid) |
| 15 | Een LocalQueue met de naam `default` geeft alle pods in die namespace automatisch een queue, ook die van JupyterHub zelf | **G** [B4][B6] | [2.4](02-geschikt-voor-onze-setup.md#24-notebooks-onder-kueue) |
| 16 | Kueue telt geen pods die er langs gaan en kent de werkelijke capaciteit van nodes niet | **A** | [1.7](01-werking.md#17-wat-kueue-tegenhoudt-en-wat-niet) |
| 17 | Eerlijk verdelen kan tussen ClusterQueues (cohort) en tussen LocalQueues (`AdmissionFairSharing`, beta), niet per gebruiker binnen één LocalQueue | **G** [B2], gevolg **A** | [1.5](01-werking.md#15-volgorde-en-eerlijkheid) |
| 18 | De chart is als bestand beschikbaar bij de GitHub-release; de image staat op `registry.k8s.io` | **G** [B5][B7] | [3.2](03-installatie-en-beheer.md#32-installeren-met-helm) |
| 19 | Zeven gebruikers passen tegelijk op vier GPU's: zeven `1g.18gb`-slices passen op één GPU, zeven `3g.71gb`-slices binnen de acht van vier GPU's. Een wachtrij ontstaat pas bij heel grote slices of lang bezette slices | **A** [B14] | [2.1](02-geschikt-voor-onze-setup.md#21-uitgangspunt-vier-gpus-zeven-gebruikers) |
| 20 | De voorbeeldbestanden zijn gecontroleerd tegen de CRD's, het chart-schema en de Kubernetes-schema's | **T** [B8][B10] | [voorbeelden](voorbeelden/) |

## Wat je nodig hebt zonder internet

Op de werkplek is alleen GitHub bereikbaar. De chart komt dus van GitHub; de image moet je via een andere route in je interne registry zetten.

| Onderdeel | Versie | Vindplaats |
|---|---|---|
| Kueue-image | v0.21.1 | `registry.k8s.io/kueue/kueue:v0.21.1` (naam gedocumenteerd, tag niet zelf gecontroleerd) |
| Helm-chart | 0.21.1 | Bestand `kueue-0.21.1.tgz` onder de GitHub-release `v0.21.1` van `kubernetes-sigs/kueue`; als alternatief `oci://registry.k8s.io/kueue/charts/kueue` (bestaan voor 0.21.1 niet gecontroleerd) |
| Helm | 3.14 of nieuwer | https://helm.sh |
| Manifest zonder Helm | v0.21.1 | `manifests.yaml` onder dezelfde release |
| Optioneel: `prometheus.yaml` en `visibility-apf.yaml` | v0.21.1 | Zelfde release |
| Optioneel: KueueViz-images | v0.21.1 | `registry.k8s.io/kueue/kueueviz-backend` en `kueueviz-frontend`; tag afgeleid, niet gecontroleerd |
| Zero to JupyterHub | 4.4.5 | Zie [onderzoekswerkplek](../2026-12-onderzoekswerkplek/README.md) |

De lijst met images staat ook in [voorbeelden/images.txt](voorbeelden/images.txt).

## Voorbeelden

Alle voorbeelden zijn gecontroleerd (**T**), niet getest op een cluster.

| Bestand | Inhoud |
|---|---|
| [01-queues.yaml](voorbeelden/01-queues.yaml) | Eén gedeelde pool: ResourceFlavor, ClusterQueue, LocalQueue |
| [02-queues-per-team.yaml](voorbeelden/02-queues-per-team.yaml) | Alternatief: een ClusterQueue per team met lenen en terugpakken |
| [03-diensten-onder-kueue.yaml](voorbeelden/03-diensten-onder-kueue.yaml) | Optioneel: een dienst met vaste quota onder Kueue |
| [04-prioriteiten-en-namespaces.yaml](voorbeelden/04-prioriteiten-en-namespaces.yaml) | Prioriteiten en een beheerde namespace |
| [05-kueue-configuratie.yaml](voorbeelden/05-kueue-configuratie.yaml) | Helm-values voor Kueue |
| [06-jupyterhub-values.yaml](voorbeelden/06-jupyterhub-values.yaml) | Notebook-pods met queue-label en langere `startTimeout` |
| [07-batchjob.yaml](voorbeelden/07-batchjob.yaml) | Een trainingsjob via de wachtrij |
| [08-zonder-kueue.yaml](voorbeelden/08-zonder-kueue.yaml) | Dezelfde doelen met `ResourceQuota` en `PriorityClass` |

## Risico's en open punten

- **Niets is op een cluster getest.** Het testplan staat in [hoofdstuk 2.6](02-geschikt-voor-onze-setup.md#26-wat-je-eerst-test).
- **Gedrag met JupyterHub is onbekend.** Er is geen documentatie van Kueue of JupyterHub over de combinatie gevonden. Wat een gebruiker ziet in de wachtrij en wat er gebeurt bij een timeout, is afgeleid.
- **Welke MIG-indeling en hoe lang is "langlopend"?** Dat bepaalt hoeveel slices voor Jobs nodig zijn, en of Jobs ooit moeten wachten. Zonder dat is de grens waarop Kueue iets oplevert niet te geven.
- **Telt de idle-culler een lopende cel als actief?** Niet onderzocht. Het bepaalt of langlopende processen in notebooks kunnen blijven staan.
- **Geldt de timeout van 30 minuten ook voor losse pods en Deployments?** De code heeft de controle, maar het is niet getest.
- **Image-tag en releasebestanden van v0.21.1** zijn niet zelf gecontroleerd; de lijst met releasebestanden kon niet worden opgevraagd.
- **De pagina `overview` (B1)** is gelezen via een tool die een samenvatting teruggeeft; de rest komt uit een lokale kopie van de documentatie en de broncode van de tag v0.21.1.
- **Volcano en YuniKorn** zijn niet vergeleken.
- **MIG met DRA en Kueue** is niet uitgeprobeerd. Kueue kan DRA-apparaten tellen (Kubernetes 1.34 of nieuwer) **G** [B2]; hoe dat uitpakt voor MIG-slices is niet onderzocht.

## Volgende stappen

1. Test eerst punt 7 uit [hoofdstuk 2.6](02-geschikt-voor-onze-setup.md#26-wat-je-eerst-test) (idle-culler en een lopende cel), want dat bepaalt of de langlopende processen in notebooks kunnen blijven.
2. Verplaats de langlopende processen naar Jobs en meet hoe vaak een Job op een vrije slice moet wachten.
3. Wachten Jobs regelmatig, installeer dan Kueue op een testcluster en doorloop het testplan in [hoofdstuk 2.6](02-geschikt-voor-onze-setup.md#26-wat-je-eerst-test).

## Wijzigingen

- 2026-12-15: eerste versie.
- 2026-12-15: opzet bevestigd door de eigenaar (vier GPU's, zeven gebruikers, langlopende processen in notebooks). Het advies voor notebooks is aangescherpt van "alleen onder voorwaarden" naar "buiten Kueue bij deze opzet"; de bevindingen over Kueue zelf zijn niet gewijzigd. Verwijzingen vanuit [gpu-opsplitsen](../2026-12-gpu-opsplitsen/README.md) en [onderzoekswerkplek](../2026-12-onderzoekswerkplek/README.md) toegevoegd.
