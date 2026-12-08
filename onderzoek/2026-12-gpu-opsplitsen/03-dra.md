# 3. DRA (Dynamic Resource Allocation)

Markering: **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Alle commando's en configuratie in dit hoofdstuk zijn niet getest.**

## Antwoord

**Nu nog niet overstappen op een bestaand cluster. Wel volgen.** De grootste winst is dat slices pas worden gemaakt als iemand ze vraagt. Die functie (`DynamicMIG`) is alpha. **G** [B14]

## 1. Hoe het werkt

Met de device plugin vraag je een **aantal** van een resource. Met DRA beschrijf je **wat voor device** je nodig hebt, en de scheduler kiest er een.

| Object | Wie maakt het | Wat het is |
|---|---|---|
| `ResourceSlice` | de DRA driver | de lijst devices op een node, met eigenschappen zoals profiel en geheugen |
| `DeviceClass` | installatie of beheerder | een categorie, bijvoorbeeld `gpu.nvidia.com` of `mig.nvidia.com` (**G** [B14]) |
| `ResourceClaimTemplate` | beheerder of gebruiker | "ik wil een device uit deze klasse", eventueel met filters en instellingen |
| `ResourceClaim` | Kubernetes, uit het template | de toewijzing voor één pod |

DRA zelf is stabiel sinds Kubernetes 1.34. **G** [B15]

## 2. Wat de NVIDIA DRA driver v0.5.1 kan

| Functie | Stand | Feature gate |
|---|---|---|
| Hele GPU toewijzen | beschikbaar | geen |
| MIG-slices die vooraf zijn gemaakt ("static MIG") | beschikbaar | geen |
| Slices op aanvraag maken ("dynamic MIG") | alpha, uit | `DynamicMIG` |
| Time-slicing met instelbaar interval | alpha, uit | `TimeSlicingSettings` |
| MPS met grenzen per claim | alpha, uit | `MPSSupport` |
| GPU aan een KubeVirt-VM (passthrough) | alpha, uit | `PassthroughSupport` |
| Gezondheidscontrole van devices | alpha, uit | `NVMLDeviceHealthCheck` |

**G** [B14]

Combinaties die niet samen kunnen: `DynamicMIG` met `MPSSupport`, `NVMLDeviceHealthCheck` of `PassthroughSupport`; en `NVMLDeviceHealthCheck` met `MPSSupport` of `PassthroughSupport`. **G** [B14]

Aandachtspunten bij dynamic MIG: **G** [B14]

- Slices die de driver niet zelf maakte, worden bij het starten **verwijderd**. Zet het niet aan op een node met slices die je wilt houden.
- Gebruik er geen `nvidia-smi mig` of `mig-parted` naast.
- Op Kubernetes 1.34 en 1.35 moet ook de gate `DRAPartitionableDevices` aan op API server en scheduler; vanaf 1.36 staat die standaard aan.

## 3. Installeren: twee wegen, allebei met een haak

**Via de GPU Operator (v26.7.0 en nieuwer).** Je installeert met een `GPUCluster` in plaats van een `ClusterPolicy`.

| Punt | Bron |
|---|---|
| Vraagt Kubernetes 1.34.2+, driver 580+ en een runtime met CDI | **G** [B7] |
| `GPUCluster` en `ClusterPolicy` kunnen niet samen in een cluster | **G** [B7] |
| NVIDIA raadt aan dit alleen bij nieuwe installaties te gebruiken | **G** [B7] |
| De RKE2-documentatie noemt het experimenteel en zegt dat overzetten van een bestaand cluster niet wordt ondersteund | **G** [B13] |
| De `GPUCluster` van v26.7.3 installeert driver, DRA driver, DCGM, DCGM exporter en een validatie, **geen MIG Manager** | **G** [B8] |

Door dat laatste moet je vaste slices dan zelf aanmaken en na elke reboot terugzetten (bijvoorbeeld met de systemd-variant van `mig-parted` op de host [B9]), of het alpha-onderdeel `DynamicMIG` gebruiken. **A**

**Los met de Helm chart van de driver.** De chart weigert te installeren voor GPU-toewijzing tenzij je `gpuResourcesEnabledOverride=true` zet, omdat de driver niet naast de gewone device plugin op dezelfde node mag draaien. **G** [B14] Op een cluster met één GPU-node vervang je dus in feite de device plugin. **A**

## 4. Voor onderzoekers verandert er weinig

Vanaf Kubernetes 1.37 is `DRAExtendedResource` stabiel (1.36: beta, aan; 1.34–1.35: alpha, uit). **G** [B15] Een `DeviceClass` kan dan een gewone resourcenaam krijgen, zodat een pod nog steeds `nvidia.com/mig-1g.18gb: 1` vraagt. **G** [B14, B15]

Wat onderzoekers nu leren, blijft dus bruikbaar als jullie later overstappen. **A**

## 5. Voorbeeld

[dra-slice.yaml](voorbeelden/dra-slice.yaml) bevat:

1. een eigen `DeviceClass` per profiel (naar de demo van de driver [B14]), met een extended resource name;
2. een `ResourceClaimTemplate`;
3. een pod die de claim gebruikt;
4. een quota op die klasse.

Een eigen klasse per maat is nodig voor een zinvolle quota: een quota op een `DeviceClass` telt devices, niet hun grootte. **A** [B15] Zet daarom ook de algemene klassen `mig.nvidia.com` en `gpu.nvidia.com` op 0, zoals in het voorbeeld.

## Tegenstrijdigheden

| Onderwerp | Ene bron | Andere bron |
|---|---|---|
| Ondersteuning van GPU-toewijzing | README van de driver v0.5.1: nog niet officieel ondersteund [B14] | GPU Operator v26.7.0 biedt het aan [B7] |
| Time-slicing op een MIG-slice | Conceptpagina: MIG-slices kunnen met time-slicing of MPS worden gedeeld [B14] | MIG-handleiding: time-slicing heeft geen effect op MIG, gebruik MPS [B14] |

Ga bij het tweede punt uit van de MIG-handleiding en test het. **A**

## Wanneer opnieuw bekijken

- `DynamicMIG` is minstens beta; en
- er is een ondersteunde overstap van `ClusterPolicy` naar `GPUCluster`, of jullie bouwen een nieuw cluster.
