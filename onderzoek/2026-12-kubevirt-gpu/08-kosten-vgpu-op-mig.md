# 8. Wat kost vGPU op MIG-slices?

Markering: **G** = gedocumenteerd, **A** = afgeleid (eigen conclusie). `[Bn]` verwijst naar [bronnen.md](bronnen.md).

Toegevoegd op 2026-12-14. Bouwt voort op [hoofdstuk 5](05-gpu-delen-mig-vgpu.md) (licentie, licentieserver) en [hoofdstuk 6](06-vgpu-met-mig-combineren.md#licentie-de-telling-is-onduidelijk) (telling).

Dit hoofdstuk bevat geen commando's of manifests. Alle bedragen zijn lijstprijzen uit NVIDIA's documentatie; er is niets op hardware of in een licentieportaal getest.

**Aanname:** "kosten" betekent wat je aan NVIDIA betaalt en wat je extra nodig hebt om vGPU te draaien. Prestatieverlies van vGPU is niet onderzocht.

## Antwoord

**vGPU op MIG-slices heeft geen eigen prijs. Je betaalt een NVIDIA AI Enterprise-licentie per GPU, en vGPU for Compute valt daaronder, ook de MIG-backed variant.** **G** [B66, B50] Bij een H200 NVL zit die licentie 5 jaar in de prijs van de kaart, bij een HGX H200 niet. **G** [B66, B34] Voor een HGX H200 is de lijstprijs 4.500 dollar per GPU voor 1 jaar en 18.000 dollar voor 5 jaar. **G** [B66]

| Situatie | Licentiekosten | Bron |
|---|---|---|
| H200 NVL | 0 extra voor 5 jaar; wel activeren, de periode start 90 dagen na verzending van de kaart | G, B66, B67 |
| HGX H200, 1 GPU met vGPU, abonnement van 1 jaar | 4.500 dollar per jaar | G, B66 |
| HGX H200, 1 GPU met vGPU, abonnement van 5 jaar | 18.000 dollar (3.600 per jaar) | G, B66 |
| HGX H200, alle 4 GPU's van een server, 5 jaar | 72.000 dollar | A, B66 |
| Per VM bij 7 VM's per GPU | 643 dollar per jaar (abonnement van 1 jaar) of 514 dollar per jaar (5 jaar) | A, B66 |

Daarnaast heb je een eigen licentieserver nodig (DLS) en reken je op beheerwerk. Dat staat hieronder.

## Prijzen

Zelfbeheerd, via de NVIDIA Partner Network, per GPU, in dollars. Lijstprijzen van de licentiegids (laatst bijgewerkt op 2 september 2026), zonder btw en zonder korting van een reseller. **G** [B66]

| Soort | Looptijd | Prijs | Onderwijs en Inception |
|---|---|---|---|
| Abonnement, met Business Standard Support | 1 jaar | 4.500 | 1.125 |
| | 2 jaar | 9.000 | 2.250 |
| | 3 jaar | 13.500 | 3.375 |
| | 4 jaar | 18.000 | 4.500 |
| | 5 jaar | 18.000 | 4.500 |
| Eeuwigdurend, met 5 jaar support | | 22.500 | 5.625 |

- Het 5-jaarsabonnement kost hetzelfde als 4 jaar. De gids zegt dat dit bij H100, H200 NVL en A800 PCIe is inbegrepen. **G** [B66]
- Business Critical Support (24/7) en een Technical Account Manager zijn extra; de prijs staat niet op de pagina. **G** [B66]
- De pagina noemt vGPU of MIG niet en zegt niets over een toeslag of korting daarvoor. **G** [B66] Dat er geen aparte prijs is voor MIG-backed vGPU is dus afgeleid. **A**
- Een prijs in euro, btw en kortingen voor een overheidsinstelling zijn niet gevonden. De reseller moet die geven. **Niet gevonden**

## Wat NVIDIA per GPU, per vGPU en per server telt

Drie regels uit NVIDIA's documentatie die elkaar aanvullen:

1. **Inkoop is per GPU.** De licentiegids zegt dat NVIDIA AI Enterprise per GPU wordt gelicentieerd, en dat er een licentie nodig is voor elke GPU in de server die software uit het pakket draait. **G** [B67] Of een GPU zonder zulke software ook een licentie nodig heeft, zegt de gids niet. **Niet gevonden**
2. **vGPU for Compute is alleen via AI Enterprise te krijgen.** **G** [B50, B32]
3. **De software dwingt af per vGPU.** Elke VM met een vGPU vraagt bij het opstarten een licentie aan bij de licentieserver. NVIDIA's pagina zegt dat een licentie tot 16 vGPU's op één GPU dekt, of één vGPU met het hele framebuffer. **G** [B32]

De pagina zegt in dezelfde tekst ook "één licentie per vGPU". Dat is de tegenspraak uit hoofdstuk 6. **Tegenspraak** [B32] De licentiegids noemt vGPU niet, maar koopt per GPU. Mijn lezing is dat je per fysieke GPU koopt en dat de licentieserver daar tot 16 vGPU-leases uit haalt. Een H200 heeft met MIG-backed vGPU maximaal 7 VM's (hoofdstuk 6), dus je blijft onder de 16. **A** Dit is niet uitdrukkelijk gedocumenteerd.

**Zo controleer je het:** activeer de licentie, laad hem in de DLS en kijk hoeveel licenties de DLS toont voor één GPU. Het aantal laat zien of een GPU 1 of 16 VM's dekt. **A**

## Bij H200 NVL: wat je nog moet regelen

- De 5 jaar zijn inbegrepen maar moeten geactiveerd worden met het serienummer van de GPU. **G** [B67, B34]
- De startdatum is de verzenddatum van de kaart plus 90 dagen en is niet te wijzigen. **G** [B67] Een deel van de 5 jaar kan dus al verstreken zijn als de server al maanden geleden is geleverd. Controleer de einddatum in het portaal. **A**
- Het abonnement hoort bij de server waarin de GPU's zitten, niet bij een andere server. **G** [B67] Verdeel je het werk later over twee servers, dan kun je een licentie niet meenemen naar de andere server. **A**
- Na 5 jaar betaal je de dan geldende prijs. Zonder geldige licentie werken VM's met vGPU's na de coulanceperiode niet meer op volle kracht (hoofdstuk 5). **A**

## Wat je naast de licentie nodig hebt

De cijfers over de licentieserver komen uit de gids van DLS 4.0.0. **G** [B69] Een prijs voor de DLS zelf staat er niet in.

| Onderdeel | Kosten of werk | Bron |
|---|---|---|
| Licentieserver (DLS) | Wordt via het licentieportaal bij de driverpakketten van AI Enterprise geleverd. Een prijs voor de DLS zelf is niet gevonden. | G, B68 |
| Een plek voor de DLS | Een VM of container met minimaal 4 vCPU's, 8 GB RAM en 15 GB schijf (DLS 4.0.0) | G, B69 |
| Hoge beschikbaarheid | Minstens 2 DLS-instanties; maximaal 9 | G, B69 |
| Air-gapped | De DLS draait zonder verbinding met NVIDIA. Je downloadt licenties in het portaal en uploadt ze handmatig. | G, B69 |
| Vernieuwen | Het licentiebestand van een DLS is 3 jaar geldig vanaf het downloaden (DLS 3.4 en nieuwer). Plan dit in. | G, B69 |
| Clients zonder netwerk | Node-locked licentie uit een bestand is mogelijk (vGPU 15.0 of nieuwer) | G, B69 |
| Een VM per gebruiker | Eigen CPU en geheugen en een eigen guest driver. 28 VM's van 64 GiB is al 1,75 TiB RAM. | A, hoofdstuk 5 |
| Beheer | Licentieserver bewaken, guest driver en vGPU Manager bij elkaar houden, na een herstart de slices opnieuw maken (hoofdstuk 5) | A |

Zonder licentie werkt een VM 20 minuten op volle kracht en daarna op idle-niveau. **G** [B31, B32] NVIDIA's licentiegids zegt daarentegen dat de software met of zonder verbinding met de licentieserver draait. **Tegenspraak** [B68] De vGPU-pagina is specifieker, dus plan zoals die zegt. **A**

## Wat het niet kost

- **MIG zonder vGPU** (containers met MIG-slices) heeft geen licentieserver nodig. NVIDIA schrijft dat de licentieserver alleen vereist is voor de vGPU for Compute-drivers. **G** [B68] Of je voor ondersteuning toch een AI Enterprise-licentie wilt, hangt af van de software die je gebruikt. De gids vraagt er een voor elke GPU die software uit het pakket draait. **G** [B67]
- **De software eromheen:** KubeVirt, de GPU Operator en de vGPU Device Manager zijn Apache-2.0. **G** [B51, B6, B41] NVIDIA's KubeVirt device plugin heeft een eigen BSD-achtige licentie (alleen de licentietekst gezien). **G** [B42]
- **Een extra server** is geen kostenpost van de licentie, maar kan wel nodig zijn: een node draait óf vGPU-VM's óf GPU-containers (hoofdstuk 5). Zie ook [hoofdstuk 6](06-vgpu-met-mig-combineren.md#een-vm-aanbod-naast-inference).

## Open punten

- **Niet gevonden:** hoeveel licenties de DLS toont voor één H200 NVL of HGX H200, en dus of de telling per GPU of per vGPU is. Controleer in het portaal.
- **Niet gevonden:** of een GPU die op de server zit maar geen AI Enterprise-software draait (bijvoorbeeld een GPU met alleen MIG-containers op een andere node) een licentie nodig heeft.
- **Niet gevonden:** prijzen in euro, kortingen, de prijs van Business Critical Support en een prijs voor de DLS.
- **Niet geverifieerd:** de prijzen op de pagina zelf; gelezen als samenvatting van een opgeslagen kopie van 26-10-2026 van een pagina die op 2-9-2026 is bijgewerkt. Controleer ze in het portaal of bij de reseller.
- **Niet onderzocht:** prestatieverlies van MIG-backed vGPU ten opzichte van MIG in een container of passthrough.
- **Tegenspraak:** NVIDIA's licentietelling (zie boven) en of de software zonder licentieserver doorwerkt.

## Vragen voor de reseller

1. Hoeveel AI Enterprise-licenties tellen we bij vGPU op MIG-slices: één per GPU, of één per vGPU?
2. Wat is de einddatum van de ingesloten licentie van onze H200 NVL-kaarten, en kan die worden geactiveerd zonder internet op de server?
3. Hebben GPU's op een node die alleen MIG-containers draait een licentie nodig?
4. Wat is de prijs na 5 jaar en voor Business Critical Support, in euro?
