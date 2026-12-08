# 3. Hardening

Markering: **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**Commando's en instellingen in dit hoofdstuk zijn niet getest op een cluster.**

## Uitgangspunt

Ga ervan uit dat een onderzoeker root kan worden in zijn eigen VM. Alles wat echt moet standhouden, dwing je **buiten** de VM af: rechten, netwerk, admission en de VM-specificatie. **A**

## 1. Rechten: het belangrijkste punt

De rol `kubevirt.io:edit` wordt standaard toegevoegd aan de Kubernetes-rol `edit` (en `admin` en `view` krijgen hun eigen KubeVirt-rollen). **G** [B4]

Wie `edit` heeft in een namespace, kan daarmee onder meer: **G** [B6]

- VM's aanmaken en wijzigen
- console, VNC, port-forward en USB-redirect gebruiken
- VM-schijven exporteren (`virtualmachineexports`; deze functie is GA en kan niet via een feature gate uit)
- snapshots, back-ups en geheugendumps maken
- schijven hotpluggen

Wie een VM-specificatie mag wijzigen, bepaalt zelf welke GPU's, secrets, service accounts en netwerken eraan hangen. **A**

**Maatregelen**

1. Zet `roleAggregationStrategy: Manual` ([kubevirt-cr.yaml](voorbeelden/kubevirt-cr.yaml)). De bijbehorende gate `OptOutRoleAggregation` is Beta in v1.10 en daarmee standaard aan. **G** [B4, B6] De documentatie noemt hem nog Alpha.
2. Beheerders maken VM's aan, bij voorkeur via Git. Onderzoekers niet.
3. Geef onderzoekers alleen de rol uit [rbac-onderzoeker.yaml](voorbeelden/rbac-onderzoeker.yaml): bekijken, starten, stoppen, herstarten en port-forward op hun eigen VM.
4. Geen `pods`, `pods/exec`, `secrets` of PVC-rechten.
5. Eén namespace per onderzoeker of project.

Let op: alle ingelogde gebruikers kunnen de KubeVirt CR lezen, ook met `Manual`. **G** [B4] Zet daar dus niets gevoeligs in.

Controleren na toepassen:

```bash
kubectl auth can-i create virtualmachines.kubevirt.io -n onderzoek-voorbeeld --as=<onderzoeker>        # no
kubectl auth can-i create pods -n onderzoek-voorbeeld --as=<onderzoeker>                               # no
kubectl auth can-i update virtualmachines.subresources.kubevirt.io/werkstation --subresource=start -n onderzoek-voorbeeld --as=<onderzoeker>   # yes
```

## 2. GPU's niet rechtstreeks in pods

Een GPU die de sandbox device plugin aanbiedt, is voor Kubernetes een gewone extended resource. Een pod die `nvidia.com/<NAAM>` aanvraagt, kan het VFIO-device krijgen. **A**

De KubeVirt-documentatie beschrijft een ingebouwde ValidatingAdmissionPolicy die dit beperkt [B2], maar:

- die staat niet in de code van v1.10.0 (**A**, uit controle van [B6]); de documentatie loopt vermoedelijk voor op de release
- ze geldt volgens dezelfde documentatie nooit voor `externalResourceProvider: true`, en dat gebruik je met de GPU Operator (**G** [B2])

Gebruik daarom een eigen regel: [blokkeer-gpu-in-pods.yaml](voorbeelden/blokkeer-gpu-in-pods.yaml). Zet die eerst op `Warn`, start een VM, en daarna op `Deny`.

Bij de DRA-route vraag je GPU's anders aan; deze regel dekt dat niet.

## 3. Netwerk

Een NetworkPolicy op de `virt-launcher` pod geldt voor de VM; labels van de VM komen op die pod. **G** [B24]

- Begin met default-deny voor inkomend **en** uitgaand verkeer ([networkpolicy.yaml](voorbeelden/networkpolicy.yaml)).
- Sta alleen DNS, de pakketmirror en benodigde databronnen toe.
- Voor `virtctl ssh` moet `virt-api` de VM kunnen bereiken: `virt-api` verbindt met het IP van de launcher pod. **G** [B1]
- Gebruik `masquerade` op het podnetwerk. Extra netwerken (Multus, bridge, SR-IOV) vallen buiten de NetworkPolicy. **A**
- Test het echt: probeer vanuit de VM de Kubernetes API, een andere VM, de registry en een databron te bereiken.

## 4. VM- en clusterinstellingen

| Instelling | Waarde | Waarom |
|---|---|---|
| `devices.autoattachGraphicsDevice` | `false` | Geen VNC |
| `virtualMachineOptions.disableSerialConsoleLog` | `{}` | Console-uitvoer niet in pod-logs |
| `seccompConfiguration...runtimeDefaultProfile` | `true` | Zonder instelling zet KubeVirt geen profiel op `virt-launcher` [B6] |
| `virtTemplateDeployment.enabled` | `false` | Staat standaard aan (Beta) en is hier niet nodig [B6] |
| Volumes in de VM | geen `serviceAccount`, geen onnodige secrets | Geen API-toegang vanuit de VM |
| `uninstallStrategy` | `BlockUninstallIfWorkloadsExist` | KubeVirt niet per ongeluk te verwijderen terwijl er VM's zijn [B6] |
| `Root` feature gate | uit laten | `virt-launcher` draait dan non-root |

De seccomp-instelling is niet getest met een GPU-VM. Start de VM niet, haal die dan eerst weg.

**Pod Security.** De namespace `kubevirt` heeft `privileged` nodig; het release-manifest zet dat. **G** [B7] Voor namespaces met VM's is niet geverifieerd dat `restricted` werkt. Het voorbeeld gebruikt `baseline` met waarschuwingen op `restricted`.

## 5. In de VM

Dit is een tweede laag, geen grens.

- Alleen SSH met sleutel, geen wachtwoorden.
- Geen `sudo` voor onderzoekers, tenzij nodig.
- Updates via de interne mirror; vervang de golden image regelmatig.
- Zet idle-uitschakeling in de VM: met `runStrategy: Manual` blijft de VM uit en komt de GPU vrij. **A**

## 6. GPU-specifieke risico's

- **NVLink-groepen** nooit over meerdere VM's verdelen (zie [01-gpu-opties.md](01-gpu-opties.md)).
- **Restdata in GPU-geheugen.** Niet gevonden: een garantie van NVIDIA dat het geheugen gewist wordt bij overdracht tussen passthrough-VM's. Ga er niet van uit. Koppel een GPU bij gevoelige data langer aan één persoon of project, of herstart de node ertussen, en test het zelf.
- **Firmware.** Root in de VM heeft directe toegang tot de GPU. Hopper-GPU's hebben een hardware root of trust en measured boot voor firmware [B22]. Houd firmware actueel; het restrisico is niet nul. **A**

## 7. Kwetsbaarheden in KubeVirt (2026)

| CVE | Kort | Voorwaarde |
|---|---|---|
| CVE-2026-13318 | SSRF via port-forward door een kwaadwillende guest agent | Opgelost in v1.10.0 [B1] |
| CVE-2026-13622 | Uitbraak naar de host via de migratieproxy | Rechten als namespace `edit` en `pods/exec` [B25] |
| CVE-2026-13201 | Symlink in `virt-handler` wijzigt bestandsrechten op de host | Toegang tot de `virt-launcher` pod [B25] |
| CVE-2026-13208 | Vervalste events voor andere VM's op dezelfde node | Gecompromitteerde `virt-launcher` [B25] |
| CVE-2026-13218 | Symlink laat hostbestand overschrijven | Toegang tot de `virt-launcher` pod [B25] |

Voor de laatste vier is niet geverifieerd in welke upstream-versie de fix zit. Draai de nieuwste patchversie en controleer de security advisories van KubeVirt. Geen `pods/exec` voor gebruikers beperkt de aanvalsroute.

## 8. Toezicht

- Zet API audit logging aan en bewaar zeker de aanroepen op `subresources.kubevirt.io` (console, port-forward, start, stop).
- GPU-metrics komen uit de VM: draai daar DCGM exporter en sta het scrapen toe in de NetworkPolicy. KubeVirt v1.10 heeft recording rules die DCGM-metrics aan VM's koppelen. **G** [B1, B6]
