# 4. Afscherming zonder VM's

Markering: **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

**De commando's in dit hoofdstuk zijn niet getest.**

## Wat een container wel en niet scheidt

| Laag | Gescheiden? | Waarmee |
|---|---|---|
| GPU-geheugen en rekeneenheden | ja | MIG [B26] |
| Welke GPU een pod krijgt | **alleen als je het dichtzet** | zie hieronder |
| Bestanden en secrets | per namespace | Kubernetes RBAC |
| Netwerk | ja, als je beleid instelt | NetworkPolicy |
| Kernel en GPU-driver | **nee** | gedeeld door alle pods op de node (**A**) |

## Kan het sterker zonder KubeVirt?

| Optie | Uitkomst voor GPU-slices |
|---|---|
| Kata Containers (pod in een kleine VM) | Niet bruikbaar. Alleen doorgeven van hele GPU's: alle GPU's gaan naar één Kata-VM, vGPU wordt niet ondersteund en de node kan dan geen gewone GPU-containers draaien. **G** [B22] MIG wordt niet genoemd. |
| gVisor | Geen MIG-ondersteuning. **G** [B23] |
| User namespaces (`hostUsers: false`) | Algemeen stabiel sinds Kubernetes 1.36 **G** [B24], maar de GPU Operator-documentatie zegt dat GPU-pods dit niet ondersteunen. **G** [B20] Container toolkit 1.20.2 heeft bovendien een fout die zulke pods laat mislukken; de oplossing was op 2026-12-04 nog niet uitgebracht. **G** [B21] Opnieuw bekijken bij een volgende versie. |

## Eerst testen: kan een pod bij niet-toegewezen GPU's?

Volgens een NVIDIA-securitybulletin kan een standaardinstallatie toelaten dat een container de device plugin omzeilt met `NVIDIA_VISIBLE_DEVICES`. **G** [B27] (alleen een fragment gelezen)

Voer dit uit in een testnamespace. De pod vraagt **geen** GPU aan. Gebruik een image met `nvidia-smi` of een CUDA-voorbeeldimage dat in je registry staat:

```bash
kubectl run gpu-lektest -n <test-namespace> --rm -i --restart=Never \
  --image=registry.example.internal/<cuda-image> \
  --overrides='{"apiVersion":"v1","spec":{"runtimeClassName":"nvidia"}}' \
  --env=NVIDIA_VISIBLE_DEVICES=all \
  --command -- nvidia-smi -L
```

Herhaal zonder `--overrides`. Zie je een GPU of MIG-device, dan staat de weg open. De maatregelen staan in het onderzoek over GPU opsplitsen (hoofdstuk "beheer", toegevoegd met PR #4). In het kort **A**:

- weiger met een admission policy pods met een `nvidia`-runtimeclass in onderzoeksnamespaces;
- zet in de container toolkit de acceptatie van de variabele voor gewone pods uit (test dit eerst: andere onderdelen kunnen ervan afhangen);
- let op images die zelf `NVIDIA_VISIBLE_DEVICES=all` zetten, zoals de CUDA-varianten van de Jupyter PyTorch-images. **G** [B17] Het [Dockerfile](voorbeelden/Dockerfile) hier doet dat niet.

## Rechten op Jobs

Wie pods of Jobs mag aanmaken in een namespace, kan daarmee ook elk secret, elke ConfigMap en elk volume in die namespace koppelen, en onder elk serviceaccount daarin draaien. Grenzen binnen een namespace zijn zwak. **G** [B24]

Gevolgen **A**:

- geef onderzoekers nooit Job-rechten in de namespace van JupyterHub: ze kunnen dan elkaars home-volume koppelen;
- maak een namespace per team (of per persoon als data niet gedeeld mag worden);
- dwing Pod Security `restricted` af, zoals in [team-namespace.yaml](voorbeelden/team-namespace.yaml).

## Netwerk

- Notebooks: alleen JupyterHub, DNS en de interne pakketindex (plus de databronnen die nodig zijn). **A**
- Trainingsjobs: geen verkeer. **A**
- Test het na het instellen: probeer vanuit een notebook een dienst te bereiken die niet mag. Netwerkbeleid dat niet getest is, telt niet.

## Afscherming als de eis hard is

| Eis | Richting |
|---|---|
| Onderzoekers mogen elkaar niet raken, gedeelde kernel is acceptabel | Dit onderzoek |
| Onderzoekscode mag de kernel van andere diensten niet delen | Eigen nodes of een eigen cluster voor onderzoek **A** |
| Elke onderzoeker in een eigen VM | [KubeVirt met vGPU](../2026-12-kubevirt-gpu/README.md) |
