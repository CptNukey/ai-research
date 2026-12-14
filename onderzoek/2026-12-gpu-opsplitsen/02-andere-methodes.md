# 2. Time-slicing, MPS, vGPU en derde partijen

Markering: **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Alle commando's en configuratie in dit hoofdstuk zijn niet getest.**

## 1. Time-slicing

De device plugin meldt één GPU (of slice) meerdere keren aan. Pods komen op dezelfde GPU en CUDA wisselt hun werk om de beurt af. **G** [B10]

| Wel | Niet |
|---|---|
| Werkt ook op GPU's zonder MIG | Geen eigen geheugen: ieder kan het hele geheugen vullen (**G** [B10]) |
| Meer gebruikers dan 7 | Geen foutisolatie: crasht er een, dan kunnen de anderen mee crashen (**G** [B10]) |
| Kan bovenop MIG-slices (**G** [B6]) | Twee "stukken" vragen geeft niet twee keer zoveel rekenkracht (**G** [B10]) |
| Geen herindeling van de GPU nodig | DCGM exporter kan metrics niet aan containers koppelen (**G** [B6]) |

Voorbeeld: [time-slicing-config.yaml](voorbeelden/time-slicing-config.yaml) laat twee gebruikers één `1g.18gb`-slice delen.

Keuzes in dat voorbeeld:

- `renameByDefault: true`: de resource heet `nvidia.com/mig-1g.18gb.shared`, zodat een gebruiker weet dat hij deelt. De niet-gedeelde naam biedt de node dan niet meer aan. **G** [B6, B10]
- `failRequestsGreaterThanOne: true`: meer dan 1 vragen wordt geweigerd. Aanbevolen door NVIDIA. **G** [B10]
- Alleen resources die in de lijst staan worden gedeeld; hele GPU's blijven exclusief. **A** [B10]
- Het geldt voor **alle** `1g.18gb`-slices op de node. Pas dus ook de quota en de JupyterHub-profielen aan de nieuwe naam aan. **A** [B10]

Inschakelen: **G** [B6]

```bash
kubectl apply -f voorbeelden/time-slicing-config.yaml

# alleen de configmap koppelen, met 'geen-delen' als standaard
kubectl patch clusterpolicies.nvidia.com/cluster-policy --type=merge \
  -p '{"spec":{"devicePlugin":{"config":{"name":"device-plugin-delen","default":"geen-delen"}}}}'

# op één node delen aanzetten
kubectl label node <node-naam> nvidia.com/device-plugin.config=licht-delen --overwrite
```

Terugdraaien: verwijder het label (`kubectl label node <node-naam> nvidia.com/device-plugin.config-`).

> **Let op:** na een wijziging **in** de ConfigMap herstart de Operator niets. Doe zelf `kubectl rollout restart -n gpu-operator daemonset/nvidia-device-plugin-daemonset`. Draaiende pods lopen door; NVIDIA raadt toch een onderhoudsmoment aan. **G** [B6] Pods die de oude resourcenaam vragen, worden daarna niet meer ingepland. **A**

## 2. MPS

Bij MPS (Multi-Process Service) draaien meerdere processen tegelijk op de GPU, elk met een begrensd deel van geheugen en rekenkracht. **G** [B10]

**Niet gebruiken voor onderzoekers:**

- In de device plugin sinds v0.15.0 als experimenteel gemarkeerd. **G** [B10]
- Werkt daar niet op GPU's met MIG aan. **G** [B10]
- Elke gebruiker krijgt een gelijk deel; maten mengen kan niet. **G** [B10]
- Time-slicing en MPS kunnen niet tegelijk in de device plugin. **G** [B10]

## 3. vGPU

vGPU geeft **virtuele machines** een deel van een GPU, op een H200 het best gecombineerd met MIG. Het vraagt een NVIDIA AI Enterprise-licentie en een eigen licentieserver. Containers hebben dit niet nodig. **A**

Uitgewerkt in het [KubeVirt-onderzoek, hoofdstuk 5](../2026-12-kubevirt-gpu/05-gpu-delen-mig-vgpu.md).

Wat daar staat, in het kort:

- vGPU op MIG-slices (MIG-backed vGPU) is gedocumenteerd voor alle GPU's met MIG, in NVIDIA AI Enterprise release 8.4 en 9.1. **G**
- Een H200 kan tot 7 VM's bedienen en de slices mogen verschillende formaten hebben, al is niet elke combinatie geldig. Zie [hoofdstuk 6](../2026-12-kubevirt-gpu/06-vgpu-met-mig-combineren.md). **G**
- Een MIG-backed vGPU doet geen P2P over NVLink; dat kan alleen met een time-sliced vGPU van een hele GPU. **G**
- MIG-backed en time-sliced vGPU's kunnen niet op dezelfde GPU. **A**
- Met DRA krijgt een VM geen MIG-slice; dat staat in [hoofdstuk 7](../2026-12-kubevirt-gpu/07-dra-met-kubevirt.md). **A**
- Eén kaart met vGPU op MIG-slices en andere kaarten met alleen MIG voor containers kan niet op één node, wel op twee soorten nodes; zie [hoofdstuk 9](../2026-12-kubevirt-gpu/09-vgpu-en-mig-naast-elkaar.md). **A**

## 4. HAMi en KAI Scheduler

Twee open-sourceprojecten die fijner kunnen verdelen dan MIG. Kort bekeken, niet getest.

| | HAMi v2.11.1 | KAI Scheduler v0.19.1 |
|---|---|---|
| Wat het is | CNCF Incubating; eigen device plugin, scheduler en webhook (**G** [B17]) | Eigen scheduler met GPU-delen (**G** [B18]) |
| Hoe je vraagt | `nvidia.com/gpumem` (MB) en `nvidia.com/gpucores` (%) (**G** [B17]) | annotaties zoals `gpu-fraction` (**G** [B18]) |
| Geheugengrens | een bibliotheek die in de container wordt geladen via `/etc/ld.so.preload` (**G** [B17]) | standaard **geen**; optioneel via HAMi-core of NvFractions (**G** [B18]) |

**Waarom niet nu (A):**

- De grens zit in software binnen de container. Voor mensen die eigen code draaien is dat geen harde scheiding zoals bij MIG.
- Het vervangt of omzeilt onderdelen van de GPU Operator, dus extra beheer en extra images.
- KAI ondersteunt de `replicas`-instelling van de device plugin niet. **G** [B18]

Opnieuw bekijken als er veel meer onderzoekers zijn dan MIG-slices en time-slicing niet voldoet.
