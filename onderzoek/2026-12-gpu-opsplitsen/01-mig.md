# 1. MIG op Kubernetes

Markering: **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Alle commando's en configuratie in dit hoofdstuk zijn niet getest.**

## 1. Wat MIG is

MIG (Multi-Instance GPU) deelt een GPU in hardware op in "instances" (slices). Elke slice heeft eigen geheugen, geheugenbandbreedte en rekeneenheden. **G** [B14]

Wat in een slice niet of beperkt kan:

| Beperking | Bron |
|---|---|
| NCCL (communicatie tussen GPU's) werkt pas vanaf versie 2.31 en dan experimenteel. Reken niet op training verdeeld over meerdere slices. | **G** [B3] |
| Geen grafische API's, behalve op RTX Pro 6000 | **G** [B3] |
| Profiling van gedeelde GPU-onderdelen wordt niet ondersteund | **G** [B3] |
| Met driver 570 of nieuwer kan één proces meerdere slices zien; oudere drivers zien er maar één | **G** [B4] |
| gVisor ondersteunt MIG niet | **G** [B21] |

**Persistentie (H200):** MIG-modus en slices overleven een reboot niet. **G** [B2] De MIG Manager zet ze terug op basis van het node-label. **G** [B9]

## 2. Strategie: `single` of `mixed`

De strategie bepaalt hoe slices in Kubernetes heten. **G** [B5]

| | `single` (standaard in v26.7.3, **G** [B8]) | `mixed` |
|---|---|---|
| Resourcenaam van een slice | `nvidia.com/gpu` | `nvidia.com/mig-1g.18gb` enzovoort |
| Hele GPU's naast slices op dezelfde node | nee | ja, als `nvidia.com/gpu` |
| Verschillende maten op één node | nee | ja |
| Eis | alle GPU's MIG aan met hetzelfde profiel, anders krijgt de node het label `...-MIG-INVALID` | geen |

**Kies `mixed`** als je hele GPU's en slices naast elkaar wilt, of meerdere maten. **A**

> **Waarschuwing:** bij `single` heet een slice `nvidia.com/gpu`. Na overschakelen naar `mixed` betekent `nvidia.com/gpu` een **hele** GPU. Een bestaande workload die een slice vraagt, krijgt dan een hele GPU of blijft `Pending`. **A** [B5] Inventariseer eerst:
>
> ```bash
> kubectl get pods -A -o json | jq -r '.items[]
>   | . as $p | .spec.containers[]
>   | (.resources.limits // {} | to_entries[] | select(.key | startswith("nvidia.com/"))) as $r
>   | "\($p.metadata.namespace)/\($p.metadata.name) \($r.key)=\($r.value)"'
> ```

Instellen:

```bash
kubectl patch clusterpolicies.nvidia.com/cluster-policy --type=merge \
  -p '{"spec":{"mig":{"strategy":"mixed"}}}'
```

Terugdraaien: dezelfde patch met `single`.

> Beheer je de Operator met Helm (bij RKE2 vaak een `HelmChart`-object), zet dan `mig.strategy: mixed` in de values. Een losse patch wordt bij de volgende upgrade overschreven. **A**

## 3. Een indeling kiezen

Er zijn twee soorten indelingen:

1. **Kant-en-klaar.** Sinds v26.3.0 maakt de MIG Manager zelf per node een ConfigMap `<node-naam>-mig-config` met onder meer `all-disabled`, `all-1g.18gb` en `all-balanced`. **G** [B5]
2. **Eigen indeling**, bijvoorbeeld per GPU iets anders. Daarvoor maak je een eigen ConfigMap.

Zie [mig-config.yaml](voorbeelden/mig-config.yaml) voor twee eigen indelingen op een node met 4 GPU's:

| Indeling | Hele GPU's | Slices |
|---|---|---|
| `onderzoek-start` | 3 (GPU 0, 1, 2) | GPU 3: 2× 1g.18gb, 1× 2g.35gb, 1× 3g.71gb |
| `onderzoek-uitgebreid` | 2 (GPU 0, 1) | GPU 3 als hierboven, GPU 2: 4× 1g.35gb |

> **Let op:** met een eigen ConfigMap gebruikt de MIG Manager die in plaats van de gegenereerde. Neem `all-disabled` dus zelf op, anders kun je niet terug. **A** [B5, B8]

Koppelen:

```bash
kubectl apply -f voorbeelden/mig-config.yaml
kubectl patch clusterpolicies.nvidia.com/cluster-policy --type=merge \
  -p '{"spec":{"migManager":{"config":{"name":"mig-onderzoek"}}}}'
```

In Helm-values is dat `migManager.config.name: mig-onderzoek`. **G** [B5]

Noteer vooraf de huidige waarde (`kubectl get clusterpolicies.nvidia.com/cluster-policy -o jsonpath='{.spec.migManager.config}'`); terugdraaien is die weer terugzetten.

## 4. Toepassen

> **Waarschuwing: dit onderbreekt GPU-werk.** De MIG Manager eist dat er geen gebruikerswerk draait op de GPU's die veranderen. **G** [B5] Tijdens het omzetten stopt hij op die node de device plugin, GFD en DCGM exporter. **G** [B5, B9] Schaal GPU-workloads eerst naar 0 en kies een onderhoudsmoment.

```bash
# 1. Wat staat er nu
kubectl get node <node-naam> -L nvidia.com/mig.config,nvidia.com/mig.config.state

# 2. Nieuwe indeling
kubectl label node <node-naam> nvidia.com/mig.config=onderzoek-start --overwrite

# 3. Wachten tot de status 'success' is
kubectl get node <node-naam> -L nvidia.com/mig.config.state -w
kubectl logs -n gpu-operator -l app=nvidia-mig-manager -c nvidia-mig-manager --tail=50

# 4. Wat biedt de node aan
kubectl get node <node-naam> -o json \
  | jq '.status.allocatable | with_entries(select(.key | startswith("nvidia.com/")))'
```

Terugdraaien: zet het label op de vorige waarde (of `all-disabled`) en wacht weer op `success`.

Goed om te weten:

- De MIG Manager slaat een GPU over die al de gewenste indeling heeft. **G** [B9] Een wijziging aan alleen GPU 2 hoort de andere GPU's dus niet te raken. **A** Test dat voordat je erop vertrouwt.
- Welke GPU welk nummer heeft, zie je met `nvidia-smi -L`. Je kiest in Kubernetes niet op welke hele GPU een pod terechtkomt, dus stop alle GPU-werk als je niet zeker weet wat waar draait. **A**
- Zet MIG niet daarnaast met de hand aan of uit met `nvidia-smi`; laat dat aan de MIG Manager. **A**
- Is de status `failed`, dan houdt vaak een proces de GPU nog bezet. **A** Bekijk de logs van de MIG Manager.
- Bij een driverupgrade van 595.91.07 naar 615.71.09 zonder reboot kan opnieuw indelen daarna mislukken (gemeld voor H100). Herstart de node na de upgrade. **G** [B7]

## 5. Gebruiken

Een pod vraagt een slice als gewone resource: zie [onderzoeker-job.yaml](voorbeelden/onderzoeker-job.yaml).

```yaml
resources:
  limits:
    nvidia.com/mig-1g.18gb: 1
```
