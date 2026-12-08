# 1. Werkplekken

Markering: **G** = gedocumenteerd, **A** = afgeleid, **T** = getest zonder cluster of GPU. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

## JupyterHub (Zero to JupyterHub 4.4.5)

De chart draait JupyterHub 5.5.5 met KubeSpawner 7.1.0. **G** [B1] De markering **T** hieronder betekent: met deze versies is de pod lokaal gegenereerd en nagekeken. [B2] Wat je ervoor nodig hebt:

| Wens | Instelling |
|---|---|
| Kiezen welke GPU-slice | `singleuser.profileList` met `extra_resource_limits` (**T**) |
| Stilstaande servers stoppen | `cull` (staat standaard aan, `timeout` 3600 seconden) (**G** [B1]) |
| Niet naar buiten | `singleuser.networkPolicy.egressAllowRules.nonPrivateIPs: false`; standaard staat dit op `true` (**G** [B1]) |
| Streng beveiligingsprofiel | `hub.config.KubeSpawner.container_security_context` en `cloudMetadata.blockWithIptables: false` (**T**) |
| Interne pakketindex, modellen offline | `singleuser.extraEnv` (**T**) |
| Gedeeld geheugen voor PyTorch | een `emptyDir` met `medium: Memory` op `/dev/shm` (**T**) |

Alles staat in [jupyterhub-values.yaml](voorbeelden/jupyterhub-values.yaml).

Let op bij de versie van het notebook-image: recente Jupyter-images bevatten `jupyterhub-singleuser` 6.2.0, terwijl de chart hub 5.5.5 draait. **G** [B17, B1] Houd beide op dezelfde hoofdversie (**A**); het [Dockerfile](voorbeelden/Dockerfile) zet versie 5 terug.

Beperking: het is een notebookomgeving met terminal, geen volledige ontwikkelmachine. **A**

## Coder 2.40.0

Elke onderzoeker krijgt een "workspace" die uit een Terraform-template wordt opgebouwd. Verbinden kan met de browser, VS Code of SSH. Een MIG-slice vraag je aan als gewone resource in de template. **A**

Air-gapped is gedocumenteerd, met deze eisen **G** [B3]:

- een externe PostgreSQL (anders downloadt Coder er zelf een);
- de Terraform-binary en de gebruikte providers in het image of op een interne mirror;
- eigen templates: de meegeleverde voorbeelden halen providers, modules, images en code-server van internet;
- telemetrie, updatecontrole en publieke STUN uitzetten;
- een licentie wordt lokaal gecontroleerd; start geen proefperiode.

De kern is AGPL-3.0, de map `enterprise` heeft een eigen licentie. **G** [B4] Betaald (Premium) zijn onder meer auditlogs, quota per gebruiker, rechten op templates, alleen-via-de-browser verbinden, groepensynchronisatie via OIDC en hoge beschikbaarheid. **G** [B4, B5]

**Wanneer kiezen:** onderzoekers willen werken zoals op een eigen Linux-machine (IDE, SSH). Het komt het dichtst bij een VM, maar is qua scheiding gewoon een container. **A**

## Onyxia 12.1.1

Een webportaal van het Franse statistiekbureau INSEE: onderzoekers starten zelf Jupyter, RStudio of VS Code uit een catalogus van Helm-charts, met koppelingen voor S3-opslag en secrets. Je kunt een eigen catalogus gebruiken. **G** [B7]

Gekeken naar de chart `jupyter-python-gpu` 2.5.11 **G** [B8]:

- de GPU-keuze in het scherm is alleen `nvidia.com/gpu`. Met MIG-strategie `mixed` heten slices anders, dus je hebt een eigen variant van de chart nodig (**A**);
- standaard staat het wachtwoord op `changeme` en het netwerkbeleid uit. Pas beide aan;
- een eigen pip- en conda-repository zijn in te stellen.

**Wanneer kiezen:** je wilt een selfservice-catalogus met meer dan notebooks en bent bereid de charts te onderhouden. **A** Een volledige air-gapped installatie is niet nagegaan.

## Eclipse Che 7.125.0

Ontwikkelomgevingen in de browser, beschreven in een "devfile". Installeren in een afgesloten omgeving is gedocumenteerd: images en operatorcatalogi spiegelen en installeren met `chectl`; één instantie per cluster. **G** [B9]

Een GPU-resource vraag je aan via `pod-overrides` of `container-overrides` in de devfile; die kunnen willekeurige podvelden aanpassen, ook `runtimeClassName`. **G** [B10] (alleen een fragment over het verwante Red Hat Dev Spaces) Gebruikers bepalen dan zelf delen van de pod, dus admission-regels zijn nodig. **A**

Het is gericht op softwareontwikkeling, niet op data-onderzoek. **A**

## Kubeflow Notebooks 2.0.0

Jupyter, RStudio en VS Code (code-server). Versie 2 is uitgebracht als **bèta** en moet nu als onderdeel van een volledige Kubeflow-installatie worden geplaatst; los installeren is alleen gepland. **G** [B6] Voor deze vraag is dat veel platform voor weinig extra. **A**

## Alleen pods en Jobs met kubectl

Geen extra platform: de onderzoeker start zelf Jobs. Goed voor trainingen, niet voor interactief werk, en de onderzoeker moet Kubernetes kennen. **A** Daarom alleen als aanvulling op JupyterHub, zie [trainen](02-trainen-en-gebruiken.md).
