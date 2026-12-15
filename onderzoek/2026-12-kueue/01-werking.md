# 1. Hoe Kueue werkt

Geldt voor Kueue v0.21.1. **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Kort:** Kueue beslist wanneer een workload mag starten. Het kijkt alleen naar quota, prioriteit en volgorde. Daarna plaatst de gewone kube-scheduler de pods op nodes.

## 1.1 Wat Kueue wel en niet doet

| Wel | Niet |
|---|---|
| Per workload bepalen: wachten, toelaten of verdringen **G** [B1] | De kube-scheduler vervangen: die kiest nog steeds de node **G** [B1] |
| Quota bijhouden per ClusterQueue, met lenen en uitlenen **G** [B2] | Nodes bijplaatsen (cluster-autoscaler) **G** [B1] |
| Workloads vasthouden totdat er quota is: een Job staat op `suspend`, een pod heeft een scheduling gate **G** [B1][B3] | Weten hoeveel GPU's er echt vrij zijn op een node. Kueue rekent met quota, niet met de werkelijke capaciteit **A** |
| Prioriteit en verdringen (preemption) **G** [B2] | Pods tellen die er niet langs zijn gekomen **A** (zie 1.6) |

De scheduling gate is een standaardonderdeel van Kubernetes: een pod met een gate staat in de status `SchedulingGated` en de scheduler negeert hem totdat de gate is verwijderd **G** [B13]. Kueue zet die gate op een pod en haalt hem weg zodra er quota is **G** [B3].

## 1.2 De objecten

| Object | Niveau | Wat het is |
|---|---|---|
| `ResourceFlavor` | cluster | Een soort capaciteit, bijvoorbeeld een groep nodes. Kan `nodeLabels` en `nodeTaints` hebben; Kueue zet de labels als nodeSelector in de pods **G** [B2] |
| `ClusterQueue` | cluster | De pot met quota per resource en flavor. Bevat de regels voor volgorde, lenen en verdringen **G** [B2] |
| `LocalQueue` | namespace | Het loket waar gebruikers hun werk aanmelden. Wijst naar één ClusterQueue **G** [B2] |
| `WorkloadPriorityClass` | cluster | Prioriteit voor Kueue, los van de prioriteit van de pod **G** [B2] |
| `Workload` | namespace | De eenheid die Kueue toelaat. Kueue maakt hem zelf aan bij elke Job of pod met een label; je maakt hem niet zelf **G** [B2] |
| `Cohort` | n.v.t. | Een groep ClusterQueues (`spec.cohortName`) die ongebruikte quota aan elkaar uitlenen **G** [B2] |

Het API-versieveld is `kueue.x-k8s.io/v1beta2`. Versie `v1beta1` wordt sinds v0.20 niet meer aangeboden **G** [B15].

## 1.3 Wat er gebeurt van aanmelden tot starten

```mermaid
flowchart TD
    A["Gebruiker maakt Job of pod<br/>met label queue-name"] --> B["Webhook van Kueue:<br/>Job op suspend, pod krijgt scheduling gate"]
    B --> C["Kueue maakt een Workload<br/>en zet hem in de LocalQueue"]
    C --> D{"Past het in de quota van<br/>de ClusterQueue of de cohort?"}
    D -- ja --> E["Toelaten: quota gereserveerd,<br/>Job gaat van suspend af,<br/>gate wordt verwijderd"]
    D -- nee --> F{"Mag het andere<br/>workloads verdringen?"}
    F -- ja --> G["Verdrongen workloads worden gestopt<br/>en gaan terug in de wachtrij"]
    G --> E
    F -- nee --> H["Wachten in de wachtrij<br/>op volgorde van prioriteit en aanmaaktijd"]
    H --> D
    E --> I["kube-scheduler plaatst de pods<br/>op een node"]
    I --> J{"Binnen de timeout Ready?<br/>standaard 30 minuten"}
    J -- nee --> K["Toelating ingetrokken,<br/>workload gaat terug in de wachtrij"]
    K --> H
    J -- ja --> L["Draait"]
```

**Stappen A tot en met E, H en K zijn gedocumenteerd** [B2][B3][B4]. In de keten zitten twee eigen controles van Kueue vóór de plaatsing door de scheduler (de quota en de optionele `AdmissionChecks`) en één erna (de timeout) **G** [B2][B4].

## 1.4 Quota

- `nominalQuota`: wat een ClusterQueue zelf heeft. `borrowingLimit`: hoeveel hij extra mag lenen van ongebruikte quota van andere ClusterQueues in dezelfde cohort. `lendingLimit`: hoeveel hij mag uitlenen **G** [B2].
- Een workload krijgt de eerste flavor in de lijst die genoeg vrije quota heeft **G** [B2].
- Een Deployment of Job vraagt alleen om resources in `requests` (en `limits`). Voor GPU-slices zoals `nvidia.com/mig-1g.18gb` is dat gewoon een extended resource: Kubernetes zet de `request` gelijk aan de `limit` **A**.
- **Elke resource die een pod vraagt moet in een `coveredResources` van de ClusterQueue staan.** Staat er één niet in, dan wordt de workload niet toegelaten en blijft hij wachten met de melding `resource ... unavailable in ClusterQueue` **G** [B4][B6]. Dat geldt ook voor bijvoorbeeld `ephemeral-storage`, als een pod dat vraagt **A**. Er zijn twee manieren om dat te omzeilen **G** [B4]:
  - `resources.excludeResourcePrefixes`: bepaalde resources buiten beschouwing laten. De GPU-resources blijven dan geteld.
  - `resources.quotaCheckStrategy: IgnoreUndeclared`: alles wat niet in de ClusterQueue staat negeren. **Dit laat een pod met een andere GPU-resource (bijvoorbeeld een hele `nvidia.com/gpu`) ongeteld door**, dus gebruik dit niet als de GPU-quota moeten kloppen **A**. De standaard is `BlockUndeclared` **G** [B6].
- Met `resources.transformations` reken je aanvragen om naar een eigen eenheid, bijvoorbeeld "GPU-punten" waarbij een grote slice meer punten kost dan een kleine **G** [B4]. Dan hoeft een team niet per profiel een quota te hebben.
- GPU's die via Dynamic Resource Allocation (DRA) worden aangevraagd, kan Kueue ook tellen, via `deviceClassMappings`. Daarvoor is Kubernetes 1.34 of nieuwer nodig **G** [B2]. Wat dat betekent voor MIG-slices met DRA staat in [gpu-opsplitsen, hoofdstuk 3](../2026-12-gpu-opsplitsen/03-dra.md) [B14].

## 1.5 Volgorde en eerlijkheid

- **Volgorde in een wachtrij:** eerst op prioriteit, dan op aanmaaktijd **G** [B2].
- `BestEffortFIFO` (standaard): een oudere workload die niet past houdt een nieuwere die wel past niet tegen. `StrictFIFO`: wel **G** [B2].
- **Eerlijk verdelen tussen teams** kan op twee manieren **G** [B2]:
  - Een eigen ClusterQueue per team in één cohort, met lenen en terugpakken (zie [voorbeeld 02](voorbeelden/02-queues-per-team.yaml)).
  - `AdmissionFairSharing` (beta, standaard aan sinds v0.15): bij concurrentie in één ClusterQueue gaan de LocalQueues voor die minder hebben gebruikt. Het gebruik verdampt na verloop van tijd.
- Er is **geen** eerlijke verdeling per gebruiker binnen één LocalQueue. Wil je dat, geef dan elke gebruiker een eigen LocalQueue (eigen namespace) **A**.

## 1.6 Verdringen (preemption)

Verdringen is instelbaar per ClusterQueue **G** [B2]:

| Instelling | Betekenis |
|---|---|
| `withinClusterQueue: LowerPriority` | Een nieuwe workload mag workloads met lagere prioriteit in dezelfde ClusterQueue verdringen. Standaard `Never` |
| `reclaimWithinCohort: Any` of `LowerPriority` | Een ClusterQueue die onder zijn eigen quota zit, mag workloads van een andere ClusterQueue verdringen die meer gebruikt dan zijn quota. Standaard `Never` |
| `borrowWithinCohort` | Verdringen terwijl de nieuwe workload zelf moet lenen. Niet te combineren met eerlijk verdelen |

**Wat verdringen met een workload doet:**

- Een Job wordt gestopt (`suspend`) en komt terug in de wachtrij **G** [B2][B4].
- **Een losse pod wordt beëindigd en verwijderd** **G** [B3]. Een Deployment of StatefulSet wordt per pod toegelaten; een verdrongen pod wordt dus verwijderd en de controller maakt een nieuwe, die weer moet wachten **G** [B3].
- Een workload kan alleen door een andere ClusterQueue worden verdrongen als zijn ClusterQueue meer gebruikt dan de eigen `nominalQuota` **G** [B2].

Dit is voor notebooks en modelservers het belangrijkste risico: werk dat niet is opgeslagen gaat verloren. Zie [hoofdstuk 2](02-geschikt-voor-onze-setup.md).

## 1.7 Wat Kueue tegenhoudt en wat niet

Kueue ziet een workload alleen als aan al deze voorwaarden is voldaan **G** [B3][B4][B6]:

1. Het soort workload staat in `integrations.frameworks`. Standaard staan onder meer `batch/job`, `pod`, `deployment` en `statefulset` aan; sinds v0.15 hoef je `pod` niet apart aan te zetten voor Deployment en StatefulSet.
2. De namespace valt onder `managedJobsNamespaceSelector`. Standaard is dat elke namespace behalve `kube-system` en `kueue-system`. Je kunt dat omdraaien naar opt-in: alleen namespaces met een label.
3. De workload heeft het label `kueue.x-k8s.io/queue-name`. Zonder label wordt hij genegeerd, tenzij `manageJobsWithoutQueueName: true` staat (dan worden ze juist vastgehouden totdat iemand een label zet), óf er in de namespace een LocalQueue met de naam `default` bestaat (dan krijgen alle pods en Jobs zonder label automatisch die queue).
4. Elke resource die de workload vraagt staat in de ClusterQueue (zie 1.4).

**Gevolgen (afgeleid):**

- Een pod die buiten Kueue om wordt aangemaakt, gaat rechtstreeks naar de kube-scheduler en kan GPU-slices pakken waar Kueue niets van weet **A**. Kueue-quota moeten dus kleiner zijn dan de fysieke capaciteit min wat buiten Kueue draait.
- Een toegelaten workload kan toch in `Pending` blijven staan als de quota hoger zijn dan wat de nodes echt kunnen leveren **A**. De timeout `waitForPodsReady` (standaard 30 minuten, sinds v0.19 standaard aan) haalt zo'n workload dan weer uit de toelating **G** [B4]. De Pod-integratie levert een `PodsReady`-controle, dus dit geldt vermoedelijk ook voor losse pods en Deployments; niet getest **A** [B6].
- Voor de volgorde zonder Kueue: de kube-scheduler zet wachtende pods op prioriteit. Past een pod niet, dan probeert hij de volgende **G** [B13]. Er is dus geen quota per team, en de documentatie noemt geen vaste volgorde op aanmaaktijd **A**.

## 1.8 Zichtbaarheid

- `kubectl get workloads -n <namespace>` en `kubectl describe workload <naam>` tonen waarom een workload wacht, bijvoorbeeld `insufficient unused quota for ... in flavor ..., 1 more needed` **G** [B4].
- De visibility API (standaard aan sinds v0.9, beta) toont de wachtrij met positie per ClusterQueue en LocalQueue. Met de juiste RBAC-rechten kunnen gebruikers de wachtrij van hun eigen LocalQueue en hun eigen positie zien **G** [B4].
- Metrics voor Prometheus: aan te zetten in de Helm-chart met `enablePrometheus` **G** [B7]. Een dashboard (KueueViz) is optioneel **G** [B7].
- JupyterHub en KubeSpawner kennen Kueue niet. In de documentatie van Kueue komen JupyterHub en notebooks niet voor, en KubeSpawner 7.1.0 bevat geen code voor wachtrijen of scheduling gates **G** [B2][B3][B4][B5][B11]. De wachtrijpositie komt dus niet vanzelf in het scherm van de gebruiker **A**.

## 1.9 Welke workloads

Stabiel in v0.21.1: batch `Job`, `JobSet`, `MPIJob`, `RayJob`/`RayCluster`/`RayService`, `AppWrapper`, `LeaderWorkerSet`, losse `Pod` en pod-groepen, `Deployment` en `StatefulSet` **G** [B1]. Beta: Kubeflow `TrainJob`. Alpha: `DisaggregatedSet` en `SparkApplication`. De oudere Kubeflow-jobs (zoals `PyTorchJob`) zijn verouderd **G** [B1].

Een Deployment wordt niet als één workload gezien: elke pod is een eigen workload. Past maar een deel binnen de quota, dan draait maar een deel van de replica's **G** [B3]. Een StatefulSet is wél één workload; schalen via Kueue wordt niet ondersteund **G** [B3]. Verander je het queue- of prioriteitslabel van een draaiende Deployment, dan volgt een uitrol; met `Recreate` is de dienst dan even weg **G** [B3].
