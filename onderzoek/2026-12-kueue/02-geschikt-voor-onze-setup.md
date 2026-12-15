# 2. Past Kueue bij onze setup?

Geldt voor Kueue v0.21.1. **G** = gedocumenteerd, **A** = afgeleid, **T** = getest. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Alles in dit hoofdstuk over gedrag in de praktijk is afgeleid en niet getest op een cluster.** Het gedrag van Kueue met JupyterHub en vLLM is nergens beschreven in de documentatie die ik heb gevonden **G** [B2][B3][B4][B5].

**Antwoord voor een server met vier GPU's in MIG-slices en zeven gebruikers (niet allemaal tegelijk actief, met enkele langlopende processen in notebooks):**

- **Kueue is hier niet nodig om te beginnen.** Zeven gebruikers passen tegelijk op vier GPU's, ook met grote slices (zie 2.1). Een wachtrij heeft pas zin als er vaker meer werk is dan slices **A**.
- **Het eigenlijke probleem zijn de langlopende processen in notebooks.** Ze houden een slice vast en hangen af van een notebookserver. Een Job past er technisch beter bij en is waar Kueue bij past, maar `kubectl` is volgens de eigenaar voor de meeste onderzoekers te complex. Daarom blijft langlopend werk voorlopig in het notebook, op een eigen profiel met een eigen slice (route A). Jobs vanuit het notebook met de Python-client (route B) kunnen, maar kosten rechten (paragraaf 2.3) **A**.
- **Vaste diensten** (modelserver, chat-webinterface, OCR-service): **buiten Kueue**. Ze moeten altijd draaien, wachten heeft geen zin en Kueue kan ze alleen maar verdringen of laten wachten **A**.
- **Notebooks**: **buiten Kueue**. Bij zeven gebruikers weegt het risico van de webhook en het verdringen niet op tegen de winst **A**. Paragraaf 2.4 geldt als dat later verandert.

## 2.1 Uitgangspunt: vier GPU's, zeven gebruikers

De eigenaar gaf op 2026-12-15 deze gegevens: één GPU-server met vier GPU's die in MIG-slices zijn verdeeld, zeven gebruikers die niet allemaal tegelijk actief zijn, en enkele langlopende processen in notebooks. Daarnaast draaien JupyterHub met CUDA, een LLM-server (zoals vLLM), een chat-webinterface en OCR. De MIG-indeling en de duur van "langlopend" zijn niet bekend. Zie [Scope en aannames](README.md#scope-en-aannames).

**Hoeveel slices passen er?** Ik ga uit van H200-GPU's, zoals in de eerdere onderzoeken (of het H200 NVL of HGX is, is onbekend). Per GPU zijn de aantallen **G** [B14]; de kolom met vier GPU's is eigen rekenwerk **A**:

| Profiel | Per GPU | Op vier GPU's |
|---|---|---|
| `1g.18gb` | 7 | 28 |
| `1g.35gb` | 4 | 16 |
| `2g.35gb` | 3 | 12 |
| `3g.71gb` | 2 | 8 |
| `4g.71gb` | 1 | 4 |
| `7g.141gb` | 1 | 4 |

Een indeling mag ook gemengd zijn (zie [gpu-opsplitsen](../2026-12-gpu-opsplitsen/README.md#welke-maat) [B14]). Gevolgen **A**:

- Zeven gebruikers met elk één slice passen tegelijk. Zeven kleine slices (`1g.18gb`) passen al op één GPU; zeven slices van `3g.71gb` passen binnen de acht die vier GPU's geven.
- Een wachtrij ontstaat pas bij heel grote slices (`4g` of `7g`, hooguit vier) of als slices lang bezet blijven.
- **Slices blijven vooral bezet door langlopende processen in notebooks.** Zo'n proces houdt de slice vast zolang de notebookserver draait, ook als de gebruiker weg is. Het stopt als de server stopt: bij verdringen, bij het opruimen van inactieve servers (de idle-culler stopt servers standaard na 3600 seconden inactiviteit **G** [B10]) of bij een herstart van de node. Of de culler een lopende cel als "actief" telt, heb ik niet onderzocht.
- Een Job past hier technisch beter: hij wacht tot er een slice vrij is, loopt zonder open notebook en kan met een checkpoint opnieuw beginnen ([voorbeeld 07](voorbeelden/07-batchjob.yaml)). Maar de onderzoeker moet hem kunnen indienen, en `kubectl` valt voor de meeste onderzoekers af. Zie 2.3.

## 2.2 Wat je zonder Kueue al hebt

| | Alleen kube-scheduler | `ResourceQuota` per namespace | Kueue |
|---|---|---|---|
| Geen slice vrij | De pod blijft `Pending` **G** [B13] | Het aanmaken van de pod wordt **geweigerd** met HTTP 403 **G** [B12] | Het werk wacht in een wachtrij **G** [B2] |
| Volgorde | Op prioriteit; past de eerste niet, dan wordt de volgende geprobeerd **G** [B13] | Niet van toepassing | Op prioriteit en daarna aanmaaktijd **G** [B2] |
| Quota per team | Nee | Ja, per namespace **G** [B12]; lenen of uitlenen bestaat niet **A** | Ja, met lenen en uitlenen **G** [B2] |
| Verdringen | Ja, met een `PriorityClass`: pods met lagere prioriteit worden verwijderd **G** [B13] | Nee | Ja, instelbaar per ClusterQueue **G** [B2] |
| Positie in de rij zien | Nee | Nee | Ja, via de visibility API **G** [B4] |
| Extra onderdeel om te beheren | Nee | Nee | Ja: controller en webhooks **G** [B7] |

Een `ResourceQuota` in de namespace van JupyterHub geeft een gebruiker dus een foutmelding bij het starten van een notebook, geen wachtrij **A**. Voorbeelden van de standaardvariant staan in [voorbeeld 08](voorbeelden/08-zonder-kueue.yaml).

## 2.3 Per soort werk

| Soort werk | Onder Kueue? | Waarom |
|---|---|---|
| Modelserver (vLLM of vergelijkbaar) | Nee, tenzij je het quota-overzicht wilt | Moet altijd draaien. Onder Kueue kan de pod worden verdrongen of ingetrokken (zie hieronder) **A** |
| Chat-webinterface | Nee | Gebruikt zelf geen GPU; een wachtrij voor CPU en geheugen is hier niet nodig **A** |
| OCR-service (altijd aan) | Nee | Zelfde reden als de modelserver |
| OCR in bulk, trainen, evalueren | **Ja**, als Job, zodra Jobs vaak moeten wachten | Past precies: wachten, prioriteit, hervatten **G** [B1]. Bij zeven gebruikers kan het ook zonder Kueue, met een vast aantal slices voor Jobs. Wie de Job indient, staat hieronder |
| Langlopende processen uit notebooks | Nu **nee**: ze blijven in het notebook (route A) | Zie hieronder. Onder Kueue komen ze pas als er Jobs zijn (route B of C) |
| Notebooks | Niet bij vier GPU's en zeven gebruikers | Zie 2.1 en 2.4 |

**Langlopende processen zonder `kubectl`.** De eigenaar meldt dat `kubectl` voor de meeste onderzoekers te complex is. Dan kan een onderzoeker geen Job indienen zoals in [onderzoekswerkplek](../2026-12-onderzoekswerkplek/02-trainen-en-gebruiken.md) [B14]. Dat onderzoek noemt zelf als terugval dat trainen in een notebook blijft, met een ruimere `cull.maxAge` [B14]. Er zijn drie routes. Alles hieronder is afgeleid en niet getest **A**:

| Route | Hoe | Voordeel | Nadeel en open vragen | Kueue |
|---|---|---|---|---|
| A. In het notebook, eigen profiel | Een apart JupyterHub-profiel voor lang werk, met een eigen slice, een ruimere `cull.maxAge` en een script dat checkpoints schrijft **G** [B10] | Geen nieuwe rechten of hulpmiddelen. Onderzoekers werken zoals nu | Het proces stopt als de notebookserver stopt, en de slice blijft bezet. Of de culler een lopende cel als actief telt, is niet onderzocht (testpunt 7) | Niet nodig: de slice is vast |
| B. Job vanuit het notebook, met de Python-client | Een functie in het notebook maakt een Job met het label `kueue.x-k8s.io/queue-name` en `suspend: true`. Kueue beschrijft het indienen van Jobs met de Python-client, vanaf een machine met kubeconfig **G** [B16]; de aanpassing voor een notebook (in-cluster aanmelden) is van mij **A**. Zie [voorbeeld 09](voorbeelden/09-job-indienen.py) | De Job loopt zonder open notebook, wacht in de rij en hervat vanaf een checkpoint. Onderzoekers hoeven alleen Python te kennen | De notebook-pod heeft een serviceaccount met rechten op Jobs nodig. KubeSpawner zet het token alleen in de pod als er een serviceaccount is ingesteld **G** [B11]; dan heeft iedere onderzoeker die rechten **A**. Wie Jobs mag maken, kan in die namespace ook elk secret en volume koppelen **G** [B14]. De home-map is in de Job niet zichtbaar, want een volume claim hoort bij één namespace **G** [B14]. De functie beperkt niets: de rechten zitten in de Role | Ja: hier past Kueue bij |
| C. Een indienformulier of -dienst | Een dienst buiten het notebook maakt de Job namens de onderzoeker | De onderzoeker heeft zelf geen rechten nodig | Niet onderzocht. Bouwen en beheren is extra werk | Ja |

**Keuze (afgeleid):** begin met route A. Het kost niets extra en past bij zeven gebruikers. Kies route B pas als lange runs vaak verloren gaan of slices te lang bezet blijven, en beoordeel dan eerst de rechten (testpunt 8). Bij route B horen een namespace per team en Pod Security `restricted`, zoals [onderzoekswerkplek, afscherming](../2026-12-onderzoekswerkplek/04-afscherming.md#rechten-op-jobs) aanbeveelt [B14].

**Waarom diensten buiten Kueue (afgeleid uit de documentatie):**

- Een Deployment wordt per pod toegelaten. Is er te weinig quota, dan draait maar een deel van de replica's **G** [B3].
- Verdringen verwijdert de pod **G** [B3].
- Een uitrol met `maxSurge` vraagt tijdelijk extra quota. Zonder vrije quota blijft de nieuwe pod wachten **A** (zie [voorbeeld 03](voorbeelden/03-diensten-onder-kueue.yaml)).
- De timeout `waitForPodsReady` (standaard 30 minuten) kan de toelating intrekken als een model te lang laadt **A** [B4][B6]. Voor grote modellen moet je dit hoger zetten (zie [voorbeeld 05](voorbeelden/05-kueue-configuratie.yaml)).
- Als Kueue uitvalt, kunnen er in beheerde namespaces geen pods worden aangemaakt (zie 2.5) **G** [B7]. Een dienst die opnieuw moet starten, start dan niet.

**Wat je dan zelf moet doen:** de GPU-slices voor de diensten vast toewijzen, bijvoorbeeld door hun MIG-profielen alleen aan hen te laten zien, en de quota van Kueue kleiner maken dan wat overblijft **A**. Kueue weet niet dat die slices bezet zijn.

Wil je de diensten toch in het overzicht, dan staat er een voorbeeld in [voorbeeld 03](voorbeelden/03-diensten-onder-kueue.yaml): een eigen ClusterQueue waarvan niets wordt uitgeleend.

## 2.4 Notebooks onder Kueue

**Voor vier GPU's en zeven gebruikers is dit niet nodig (zie 2.1).** Lees dit als het aantal gebruikers of de vraag naar slices groeit.

**Wat het oplevert:** een gebruiker krijgt bij een volle pool geen foutmelding maar komt in een rij; teams hebben een eigen quota; batchjobs kunnen plaatsmaken **A**.

**Hoe het werkt (G waar vermeld):**

1. De notebook-pod krijgt het label `kueue.x-k8s.io/queue-name`. Bij Zero to JupyterHub 4.4.5 doe je dat met `singleuser.extraLabels`; per profiel kan het met `extra_labels` in `kubespawner_override`, en dat wordt samengevoegd met de rest **G** [B10][B11]. Zie [voorbeeld 06](voorbeelden/06-jupyterhub-values.yaml).
2. Kueue houdt de pod vast met een scheduling gate **G** [B3]. Dit geldt voor pods in namespaces die Kueue beheert **G** [B6].
3. Is er quota, dan haalt Kueue de gate weg en plaatst de scheduler de pod **G** [B3].

**Wat er mis kan gaan (afgeleid, niet getest):**

| Probleem | Uitleg |
|---|---|
| Start mislukt terwijl je nog in de rij staat | KubeSpawner wacht tot de pod `Running` is, maximaal `start_timeout` seconden **G** [B11]. In Zero to JupyterHub 4.4.5 is dat standaard 300 seconden (`singleuser.startTimeout`) **G** [B10]. Een pod die op quota wacht, draait nog niet **A**. Zet de waarde hoger |
| Gebruiker ziet niet dat hij in een rij staat | Geen integratie tussen JupyterHub en Kueue gevonden **G** [B2][B3][B4][B5][B11]. De gebruiker ziet de gewone startvoortgang **A** |
| Notebook wordt verdrongen | De pod wordt verwijderd **G** [B3]. Niet-opgeslagen werk is weg. Geef notebooks daarom de hoogste prioriteit: met `withinClusterQueue: LowerPriority` verdringt alleen een hogere prioriteit **G** [B2]. Laat notebooks ook niet lenen van andere ClusterQueues (`borrowingLimit: 0`): een workload die geleende quota gebruikt, kan door de eigenaar worden teruggepakt **G** [B2] |
| Notebooks houden een slice vast terwijl niemand werkt | Kueue meet geen gebruik. Gebruik de idle-culler van JupyterHub: standaard aan, stopt een server na 3600 seconden niet-actief **G** [B10] |
| Hub en proxy raken ook in de rij | Alleen als in de namespace van JupyterHub een LocalQueue `default` staat of `manageJobsWithoutQueueName: true` is ingesteld **G** [B4][B6]. Doe dat niet in die namespace |
| Eén gebruiker neemt alle quota | Binnen één LocalQueue is er geen eerlijke verdeling per gebruiker (zie 1.5) **A**. KubeSpawner kan elke gebruiker in een eigen namespace starten (`enable_user_namespaces`, standaard uit), maar de hub heeft dan veel meer rechten nodig en de pod-reflector gaat over alle namespaces **G** [B11]. Niet verder onderzocht |

**Eigen oordeel (afgeleid):** voor notebooks levert Kueue weinig op zolang er genoeg slices zijn en weinig gelijktijdige gebruikers, zoals bij zeven gebruikers op vier GPU's. Het begint te lonen als Jobs en notebooks om dezelfde slices vechten: dan geeft de prioriteit een duidelijk antwoord op de vraag wie voorgaat. Een langlopend proces in een notebook is het slechtste geval voor verdringen: het gaat bij verdringen volledig verloren.

## 2.5 Beheerlast en risico's

- **Webhook met `Fail`.** Met de Pod-integratie aan heeft de Pod-webhook `failurePolicy: Fail` **G** [B7]. Valt Kueue weg, dan kunnen in beheerde namespaces geen nieuwe pods worden aangemaakt. Bij Helm is de selector van die webhook gelijk aan `managedJobsNamespaceSelector` **G** [B7]. Gebruik daarom opt-in (alleen namespaces met een label) en neem de namespaces met diensten en met JupyterHub zelf niet op, tenzij nodig **A**.
- **Quota die niet kloppen.** Kueue telt alleen wat door Kueue gaat. Pods die er langs gaan, nemen slices in die Kueue als vrij ziet **A**.
- **Resources die niet in de ClusterQueue staan.** Standaard blokkeert dat de workload (zie 1.4) **G** [B4][B6].
- **MIG-indeling.** Kueue kan MIG niet veranderen. Een quota van acht kleine slices zegt niets over de vraag of de GPU's ook zo zijn ingedeeld **A**.
- **Versies.** Kueue v0.21.1 ondersteunt officieel Kubernetes 1.35 en nieuwer **G** [B5]. De API `v1beta1` is verdwenen; gebruik `v1beta2` **G** [B15].
- **Verwijderen.** Kueue verwijderen vraagt een volgorde (eerst de Kueue-objecten, dan de installatie), anders blijven finalizers hangen **G** [B5]. Zie [hoofdstuk 3](03-installatie-en-beheer.md).

## 2.6 Wat je eerst test

Dit is het kleinste testplan om de afgeleide punten te controleren, op een testcluster met een of twee MIG-slices:

1. Notebook-pod met label, quota vol: wat ziet de gebruiker, en na hoeveel tijd mislukt de start (met `startTimeout` 300 en 900)?
2. Een batchjob met lage en een notebook met hoge prioriteit: wordt de job gestopt en komt hij later terug?
3. Een pod zonder label en een pod met een ongeteld resource (`ephemeral-storage`): wordt de ene genegeerd, blokkeert de andere?
4. Een modelserver die langer dan de timeout nodig heeft om te laden: wordt de toelating ingetrokken?
5. Een uitrol van een Deployment bij volle quota.
6. Kueue-pod stoppen: kan er dan nog een pod worden aangemaakt in een beheerde namespace en in een niet-beheerde?
7. Een notebook met een langlopende cel (uren, zonder invoer): telt de idle-culler dat als actief, of stopt hij de server na het uur? Dit is los van Kueue en bepaalt of langlopende processen in notebooks kunnen blijven (route A).
8. Route B: dien met het serviceaccount uit [voorbeeld 09](voorbeelden/09-job-vanuit-notebook.yaml) een Job in vanuit een notebook. Controleer (a) dat de Job in de wachtrij komt en later start, (b) dat het notebook geen Job kan maken in een andere namespace, (c) wat een gebruiker nog meer kan met het token (probeer een secret of volume in de teamnamespace te koppelen), en (d) dat een Job die wacht zichtbaar is voor de gebruiker.

## 2.7 Alternatieven

Niet onderzocht: Volcano en Apache YuniKorn. De GPU-scheduler KAI komt aan bod in [gpu-opsplitsen, hoofdstuk 2](../2026-12-gpu-opsplitsen/02-andere-methodes.md) [B14]. Zonder zo'n onderdeel kun je met `ResourceQuota` en `PriorityClass` al veel, met als nadeel dat er geen wachtrij is (zie 2.2).
