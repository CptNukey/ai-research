# 3. Installeren en beheren

Geldt voor Kueue v0.21.1. **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Alle commando's en configuratie in dit hoofdstuk zijn niet getest.** Doe de eerste installatie op een testcluster.

**Kort:** een Helm-installatie met één image uit je eigen registry. De chart staat als bestand bij de GitHub-release, dus die kun je op de werkplek ophalen. De image staat op `registry.k8s.io` en moet je dus via een andere route in je registry zetten.

## 3.1 Wat je nodig hebt

Zie ook de tabel in de [README](README.md#wat-je-nodig-hebt-zonder-internet) en [images.txt](voorbeelden/images.txt).

| Eis | Waarde | Bron |
|---|---|---|
| Kubernetes | 1.35 of nieuwer wordt officieel ondersteund en getest | **G** [B5] |
| Helm | 3.14 of nieuwer | **G** [B5] |
| Certificaten voor de webhook | Kueue regelt dat zelf; cert-manager is optioneel | **G** [B5] |
| Namespace van Kueue | `kueue-system` | **G** [B5] |

De Helm-chart in de repository verwijst standaard naar een staging-registry. Bij de release worden dat `registry.k8s.io/kueue/...`-images met de tag van de release **G** [B7]. Daarom zet voorbeeld 05 de image expliciet op je eigen registry.

## 3.2 Installeren met Helm

1. Haal de chart op bij de release: `kueue-0.21.1.tgz` onder de GitHub-release van v0.21.1 **G** [B5]. Dat het bestand voor v0.21.1 bestaat, heb ik niet zelf gecontroleerd.
2. Zet de image uit [images.txt](voorbeelden/images.txt) in je interne registry.
3. Pas [voorbeeld 05](voorbeelden/05-kueue-configuratie.yaml) aan: je registry en welke namespaces Kueue beheert.
4. Installeer:

```shell
helm install kueue ./kueue-0.21.1.tgz \
  --namespace kueue-system --create-namespace \
  -f 05-kueue-configuratie.yaml \
  --wait --timeout 300s
```

   Dit is de variant uit de documentatie met een lokale chart **G** [B5]; **niet getest**.

5. Controleer: `kubectl get pods -n kueue-system` en `kubectl get crd | grep kueue`.

**Zonder Helm:** `kubectl apply --server-side -f manifests.yaml` met het bestand van de release **G** [B5]. De configuratie staat dan in de ConfigMap `kueue-manager-config` (sleutel `controller_manager_config.yaml`) **G** [B5]. Na een wijziging moet de controller opnieuw starten: `kubectl delete pods --all -n kueue-system` **G** [B4].

**Waarschuwing:** dat laatste commando stopt de controller kort. In die tijd kunnen er in beheerde namespaces geen pods worden aangemaakt (zie [hoofdstuk 2.5](02-geschikt-voor-onze-setup.md#25-beheerlast-en-risicos)). Herstel: de controller start vanzelf opnieuw; er gaat niets verloren **A**.

## 3.3 Wachtrijen aanmaken

1. De namespaces met de labels: [voorbeeld 04](voorbeelden/04-prioriteiten-en-namespaces.yaml). Vervang `<team>`.
2. De ResourceFlavor, ClusterQueue en LocalQueue: [voorbeeld 01](voorbeelden/01-queues.yaml), of per team [voorbeeld 02](voorbeelden/02-queues-per-team.yaml).
3. Pas de aantallen en de profielnamen aan op wat de nodes echt aanbieden: `kubectl describe node <node-naam>`, onder `Allocatable`.
4. Probeer een batchjob: [voorbeeld 07](voorbeelden/07-batchjob.yaml), `kubectl create -f` (niet `apply`).
5. Kijk wat er gebeurt: `kubectl get workloads -n onderzoek-<team>` en `kubectl describe workload <naam>` **G** [B4].

## 3.4 Bijhouden

| Wat | Hoe | Bron |
|---|---|---|
| Wachtrij per ClusterQueue | `kubectl get --raw "/apis/visibility.kueue.x-k8s.io/v1beta2/clusterqueues/<naam>/pendingworkloads"` | **G** [B4] |
| Wachtrij per LocalQueue | `kubectl get --raw "/apis/visibility.kueue.x-k8s.io/v1beta2/namespaces/<namespace>/localqueues/<naam>/pendingworkloads"` | **G** [B4] |
| Queues in een namespace | `kubectl get queues -n <namespace>` (`queues` is een alias voor `localqueues`) | **G** [B2] |
| Metrics | In Helm `enablePrometheus: true`; voor Prometheus Operator ook `prometheus.yaml` bij de release | **G** [B5][B7] |
| API Priority and Fairness voor de visibility API | `enableVisibilityAPF: true` in de chart, of `visibility-apf.yaml` bij de release | **G** [B4][B7] |
| Dashboard | KueueViz: `enableKueueViz: true`; twee extra images | **G** [B7] |

De installatie maakt de rollen `kueue-batch-admin-role` en `kueue-batch-user-role` aan **G** [B4]. Voor de visibility API zijn daarnaast eigen rollen nodig; de documentatie geeft een voorbeeld van een ClusterRole en ClusterRoleBinding **G** [B4].

## 3.5 Als het niet werkt

Dit zijn de gevallen die uit de documentatie en de broncode volgen. Niets hiervan is op een cluster gezien.

| Wat je ziet | Waarschijnlijke oorzaak | Wat te doen |
|---|---|---|
| Een Workload blijft wachten met `resource ... unavailable in ClusterQueue` | De pod vraagt een resource die niet in `coveredResources` staat, bijvoorbeeld `ephemeral-storage` of een andere GPU-resource **G** [B6] | Zet de resource in de ClusterQueue, of `excludeResourcePrefixes` (zie [hoofdstuk 1.4](01-werking.md#14-quota)) |
| Er komt helemaal geen Workload | Geen label, of de namespace is niet beheerd **G** [B4][B6] | Controleer het label op de pod en het label op de namespace |
| Een pod staat op `SchedulingGated` | Kueue wacht op quota **G** [B13] | `kubectl describe workload` voor de reden |
| Een pod is `Pending` terwijl de Workload is toegelaten | De node heeft die slice niet echt vrij **A** | Vergelijk de quota met `Allocatable`; kijk of pods buiten Kueue slices bezet houden |
| Een workload wordt na ongeveer 30 minuten ingetrokken | `waitForPodsReady` **G** [B4] | Verhoog `waitForPodsReady.timeout` |
| Pods kunnen niet worden aangemaakt in een beheerde namespace | De Kueue-controller of de webhook is niet bereikbaar; de webhook staat op `Fail` **G** [B7] | Herstel de controller. Tijdelijk de namespace uit de selector halen kan, maar dat is een wijziging in de webhook-configuratie |

## 3.6 Upgraden, terugdraaien en verwijderen

- **Upgraden:** lees de releasenotes van elke nieuwe `.0`-versie die je passeert, en van de patchreleases binnen de versie waar je naartoe gaat **G** [B5].
- **Terug naar een versie vóór v0.21:** eerst `kubectl delete apiservice v1beta2.visibility.kueue.x-k8s.io`, anders valt de visibility API weg **G** [B5].
- **Verwijderen:** dit is niet terug te draaien: je verliest de Workloads en de queues. Verwijder **eerst** de objecten van Kueue terwijl de controller nog draait, in deze volgorde, anders blijven ze met finalizers in `Terminating` hangen **G** [B5]:
  1. Jobs en pods die onder Kueue draaien
  2. Workloads
  3. LocalQueues en ClusterQueues
  4. Cohorts, ResourceFlavors en AdmissionChecks
  5. Topologies

  Verwijder daarna pas Kueue zelf: `helm uninstall kueue --namespace kueue-system` **G** [B5].
