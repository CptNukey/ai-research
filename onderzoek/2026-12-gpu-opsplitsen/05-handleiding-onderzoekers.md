# Handleiding: werken met een stukje GPU

Voor onderzoekers die op het Kubernetes-cluster werken.

> **Voor de beheerder:** dit is een concept. Pas de maten, namen en tijden aan jullie inrichting aan en test de voorbeelden voordat je dit uitdeelt.

## Wat je krijgt

Een grote GPU (H200, 141 GB) is verdeeld in kleinere stukken. Zo'n stuk heet een **MIG-slice**. Je slice heeft eigen geheugen en eigen rekenkracht: anderen kunnen die niet gebruiken, en jij die van hen niet.

## Welke maat kies je

| Maat | GPU-geheugen (iets minder bruikbaar) | Rekenkracht | Waarvoor ongeveer |
|---|---|---|---|
| `1g.18gb` | 18 GB | 1/7 | code uitproberen, kleine modellen, embeddings |
| `1g.35gb` | 35 GB | 1/7 | groter model dat vooral geheugen vraagt |
| `2g.35gb` | 35 GB | 2/7 | fine-tunen van kleinere modellen |
| `3g.71gb` | 71 GB | 3/7 | grotere modellen en zwaarder trainen |

Niet elke maat hoeft beschikbaar te zijn. **Kies de kleinste die past.** Een slice die je vasthoudt, kan niemand anders gebruiken.

De kolom "waarvoor" is een inschatting. Of jouw model past, hangt af van modelgrootte, precisie, batchgrootte en contextlengte.

## In JupyterHub

1. Start je server en kies een profiel met de gewenste maat.
2. Controleer in een notebook wat je hebt:

```python
import torch
print(torch.cuda.is_available())
p = torch.cuda.get_device_properties(0)
print(p.name, round(p.total_memory / 1024**3, 1), "GiB")
```

3. **Klaar? Stop je server** (File → Hub Control Panel → Stop My Server). Een tabblad sluiten is niet genoeg.

Een kernel die een model heeft geladen, houdt dat geheugen bezet. Herstart de kernel als je geheugen wilt vrijmaken.

## Als Job (voor lange berekeningen)

Een Job draait door zonder browser en geeft de slice vrij zodra hij klaar is.

```yaml
apiVersion: batch/v1
kind: Job
metadata:
  name: mijn-training
spec:
  backoffLimit: 0
  activeDeadlineSeconds: 28800        # stopt na 8 uur
  template:
    spec:
      restartPolicy: Never
      containers:
        - name: werk
          image: registry.example.internal/onderzoek/pytorch:<tag>
          command: ["python", "/werk/train.py"]
          resources:
            requests:
              cpu: "4"
              memory: 32Gi
            limits:
              memory: 32Gi
              nvidia.com/mig-1g.18gb: 1
```

Je code en data moet je zelf beschikbaar maken (in het image of via een volume). Vraag je beheerder hoe.

```bash
kubectl apply -f mijn-job.yaml -n <jouw-namespace>
kubectl get pods -n <jouw-namespace>
kubectl logs -f job/mijn-training -n <jouw-namespace>
kubectl delete job mijn-training -n <jouw-namespace>   # opruimen, of eerder stoppen
```

`kubectl delete job` verwijdert ook de logs. Bewaar wat je nodig hebt eerst.

## Wat niet kan in een slice

- Training verdelen over meerdere slices: reken daar niet op.
- Meer geheugen "erbij lenen". Past het niet, kies een grotere maat.
- Grafische toepassingen (OpenGL, Vulkan).
- Zet niet zelf `NVIDIA_VISIBLE_DEVICES` of `runtimeClassName`. Vraag een GPU alleen aan via `resources.limits`.

## Als het niet werkt

| Wat je ziet | Oorzaak | Wat je doet |
|---|---|---|
| Pod blijft `Pending` | alle slices van die maat zijn bezet | wachten, of een andere maat. Kijk met `kubectl describe pod <pod>` |
| Fout met `exceeded quota` (bij een Job: `kubectl describe job <naam>`) | je namespace zit aan zijn grens | eigen oude jobs opruimen |
| `CUDA out of memory` | model of batch past niet | kleinere batch, lagere precisie (bijvoorbeeld 16-bit), of grotere maat |
| `torch.cuda.is_available()` is `False` | geen slice aangevraagd, of een PyTorch zonder CUDA | profiel of YAML controleren; juiste image gebruiken |
| Resource met `.shared` in de naam | je deelt dit stuk met anderen | geen geheugen- of snelheidsgarantie; niet gebruiken voor metingen |
