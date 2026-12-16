# ai-research

Onderzoeken naar specifieke technische vragen, uitgevoerd door Claude en beoordeeld via pull requests.

De regels staan in [CLAUDE.md](CLAUDE.md).

## Een onderzoek aanvragen

1. Maak een issue met het sjabloon **Onderzoeksvraag** (of stel de vraag direct in de chat).
2. Zeg in de chat bijvoorbeeld: *"Pak issue 3 op in CptNukey/ai-research, volgens CLAUDE.md."*
   Claude start niet vanzelf wanneer er een issue wordt aangemaakt.
3. Beoordeel de pull request. Geef opmerkingen of merge.

## Structuur

```
CLAUDE.md            regels
onderzoek/           één map per onderzoek (JJJJ-MM-korte-naam)
templates/           sjabloon voor een nieuw onderzoek
.github/             sjablonen voor issues en pull requests
```

## Index

| Onderzoek | Vraag | Status | Laatst bijgewerkt |
|---|---|---|---|
| [Een vrijere werkplek dan JupyterHub](onderzoek/2026-12-vrije-werkplek/README.md) | Wat kan er naast KubeVirt om onderzoekers met een deel van een GPU meer vrijheid te geven (pakketten, root, Docker, SSH), op een cluster waar ook vLLM draait? Antwoord, opties en tests in het README. | afgerond | 2026-12-16 |
| [Alternatieven voor KubeVirt](onderzoek/2026-12-onderzoekswerkplek/README.md) | Hoe werken onderzoekers air-gapped met een deel van een GPU, zonder VM's: trainen en modellen gebruiken met PyTorch? | afgerond | 2026-12-08 |
| [KubeVirt met H200-GPU's](onderzoek/2026-12-kubevirt-gpu/README.md) | Kunnen onderzoekers dichtgezette GPU-VM's krijgen in plaats van JupyterHub, ook met een deel van een GPU (MIG, vGPU), wat verandert er met DRA, wat kost vGPU en hoe combineer je vGPU en MIG met de GPU Operator en kan een VM via DRA een MIG-slice krijgen? Welke andere routes bestaan er om een GPU te delen (HAMi, Open-IOV, Harvester)? Kun je een server met KVM splitsen in een containernode en een vGPU-node? Conclusie in hoofdstuk 10, andere routes en Harvester in hoofdstuk 11, server splitsen met KVM in hoofdstuk 12. | afgerond | 2026-12-16 |
| [Een GPU opdelen voor onderzoekers](onderzoek/2026-12-gpu-opsplitsen/README.md) | Hoe deel je een GPU op (MIG, time-slicing, vGPU, DRA) en geef je onderzoekers veilig een klein stuk? | afgerond | 2026-12-14 |
| [Kueue: wachtrij en quota voor GPU-werk](onderzoek/2026-12-kueue/README.md) | Wat is Kueue, hoe werkt het, en past het bij een AI-opzet met notebooks, modelservers en batchwerk op een GPU-server? Komt GPU-gebruik dan in een wachtrij? | afgerond | 2026-12-15 |
