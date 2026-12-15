# 4. Beheer: toegang, quota, JupyterHub en monitoring

Markering: **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Alle commando's en configuratie in dit hoofdstuk zijn niet getest.**

## 1. Toegang tot GPU's dichtzetten

### Het probleem

MIG scheidt slices van elkaar, maar dat helpt niet als een pod zelf kan kiezen welke GPU's hij krijgt.

- Volgens een NVIDIA-securitybulletin (januari 2025) kan een standaardinstallatie van de GPU Operator toelaten dat een container zonder extra rechten de device plugin omzeilt met de variabele `NVIDIA_VISIBLE_DEVICES`. **G** [B12] (alleen een fragment gelezen; de pagina was niet op te vragen)
- In container toolkit v1.20.2 staat `accept-nvidia-visible-devices-envvar-when-unprivileged` standaard op `true`. **G** [B11]
- Met CDI aan (standaard in v26.7.3) is `nvidia` niet de standaardruntime. **G** [B8] De omweg vraagt dan een nvidia-runtimeclass in de pod, zoals `runtimeClassName: nvidia`. **A** [B8, B11]
- Is `nvidia` wel de standaardruntime (CDI uit, of zelf zo ingesteld), dan is geen `runtimeClassName` nodig. Veel CUDA-images zetten de variabele zelf al op `all`. **A**

### Testen

Doe dit in een testnamespace. De pod vraagt **geen** GPU aan.

```bash
kubectl run gpu-lektest -n <test-namespace> --rm -i --restart=Never \
  --image=registry.example.internal/nvidia/k8s/cuda-sample:vectoradd-cuda12.5.0 \
  --overrides='{"apiVersion":"v1","spec":{"runtimeClassName":"nvidia"}}' \
  --env=NVIDIA_VISIBLE_DEVICES=all \
  --command -- nvidia-smi -L
```

Herhaal het zonder de regel `--overrides`.

| Uitkomst | Betekenis |
|---|---|
| Een lijst met GPU's of MIG-devices | **Open.** Neem de maatregelen hieronder. |
| Een foutmelding (`nvidia-smi` niet gevonden, geen devices), of de pod wordt geweigerd | Deze weg is dicht. |

### Maatregelen

**A. Blokkeer de runtimeclass voor onderzoekers** (kleinste ingreep): [admission-policy.yaml](voorbeelden/admission-policy.yaml). Met CDI hebben gewone GPU-pods geen `runtimeClassName` nodig. **G** [B13]

> Controleer eerst of iets in die namespaces nu al `runtimeClassName: nvidia` zet, bijvoorbeeld de JupyterHub-configuratie. Die pods worden anders geweigerd.
>
> ```bash
> kubectl get pods -A -o json | jq -r '.items[]
>   | select(.spec.runtimeClassName // "" | startswith("nvidia"))
>   | "\(.metadata.namespace)/\(.metadata.name) \(.spec.runtimeClassName)"'
> ```

Zet daarnaast Pod Security op `baseline`, zodat `privileged` en `hostPath` niet kunnen.

> **Waarschuwing voor JupyterHub:** Zero to JupyterHub voegt standaard aan elke notebookserver een init-container met extra rechten (`NET_ADMIN`) toe, via `singleuser.cloudMetadata.blockWithIptables: true`. **G** [B19] `baseline` weigert die, dus servers starten dan niet meer. **A** Op eigen hardware is er meestal geen cloud-metadataserver; zet de optie dan op `false`. De NetworkPolicy van de chart blijft dat adres standaard blokkeren. **G** [B19]

```bash
# eerst kijken wat zou worden geweigerd (verandert niets)
kubectl label --dry-run=server --overwrite namespace <onderzoek-namespace> \
  pod-security.kubernetes.io/enforce=baseline

# daarna echt zetten
kubectl label namespace <onderzoek-namespace> \
  pod-security.kubernetes.io/enforce=baseline gpu-beperkt=true
```

Terugdraaien: `kubectl label namespace <onderzoek-namespace> pod-security.kubernetes.io/enforce- gpu-beperkt-`

**B. Negeer de variabele voor alle containers zonder extra rechten** (geldt voor het hele cluster). In de values van de GPU Operator:

```yaml
toolkit:
  env:
    - name: ACCEPT_NVIDIA_VISIBLE_DEVICES_ENVVAR_WHEN_UNPRIVILEGED
      value: "false"
```

Voeg dit toe aan wat al onder `toolkit.env` staat (bij RKE2 bijvoorbeeld `CONTAINERD_SOCKET`), vervang de lijst niet.

- Met CDI geeft de device plugin devices door via CDI, dus gewone GPU-pods blijven werken. **A** [B8]
- De eigen pods van de Operator zijn `privileged` en houden toegang. **A** [B8]
- Staat CDI **uit**, doe dit dan niet zo: de device plugin gebruikt dan zelf die variabele. Dan zijn ook `ACCEPT_NVIDIA_VISIBLE_DEVICES_AS_VOLUME_MOUNTS=true` en `DEVICE_LIST_STRATEGY=volume-mounts` nodig. **G** [B12]

> **Waarschuwing:** elke pod die nu zonder GPU-aanvraag via deze variabele een GPU gebruikt, raakt die kwijt. Zoek die eerst op. De toolkit past bovendien de containerd-configuratie aan; bij RKE2 herstart daarmee RKE2 zelf. **G** [B13] Op een cluster met één node is dat een korte onderbreking. Terugdraaien: de regel weer verwijderen.

Doe na A of B de test opnieuw.

## 2. Quota

Een `ResourceQuota` begrenst het aantal slices per namespace. Voor extended resources gebruik je het voorvoegsel `requests.`. **G** [B15] Zie [resourcequota.yaml](voorbeelden/resourcequota.yaml).

Let op:

- Een resource die **niet** in de quota staat, is onbegrensd. Zet dus ook alles wat niet mag op `"0"`, en werk de quota bij na een andere indeling. **A**
- De quota geldt voor de namespace, niet per persoon. Draaien alle JupyterHub-gebruikers in één namespace, dan komt de grens per persoon uit het profiel: 1 slice per server, en 1 server per persoon zolang "named servers" uit staat. **A**
- Is de quota vol, dan wordt een nieuwe pod geweigerd. Is er quota maar geen vrije slice, dan blijft de pod `Pending`. **A**

Wil je een wachtrij in plaats van weigeren of `Pending`, dan is Kueue de kandidaat; die kan ook met DRA rekenen (**G** [B16]). Uitgewerkt in het [onderzoek naar Kueue](../2026-12-kueue/README.md); MIG-slices met DRA en Kueue zijn daar niet uitgeprobeerd.

## 3. JupyterHub

Met een profielkeuze kiest de onderzoeker een maat: zie [jupyterhub-values.yaml](voorbeelden/jupyterhub-values.yaml) (Zero to JupyterHub 4.4.5, **G** [B19]).

- Een draaiende notebookserver houdt zijn slice vast, ook als niemand iets doet. Laat stilstaande servers opruimen (`cull`). **A** [B19] Opruimen stopt de server: wat alleen in het geheugen stond, is dan weg. Meld dat aan gebruikers.
- Test of een lange berekening zonder open browser niet wordt afgebroken. Gebruik anders een Job.
- Zijn alle slices van een maat bezet, dan lukt het starten niet binnen de wachttijd. Vertel gebruikers dat. **A**

## 4. Monitoring

De GPU Operator levert de DCGM exporter mee.

- Bij MIG rapporteert DCGM exporter per GPU instance, niet per hele GPU. **G** [B20] In de metrics herken je de slice aan labels zoals `GPU_I_PROFILE` en `GPU_I_ID`. **A**
- Bij time-slicing kan DCGM exporter metrics niet aan containers koppelen. **G** [B6]

Begin met deze twee, per slice (**A**, controleer of ze bij jullie gevuld zijn):

| Vraag | Metric |
|---|---|
| Wordt de slice gebruikt? | `DCGM_FI_PROF_GR_ENGINE_ACTIVE` |
| Hoeveel geheugen is bezet? | `DCGM_FI_DEV_FB_USED` |

Daarmee zie je slices die wel zijn toegewezen maar niets doen, en of de gekozen maten kloppen.
