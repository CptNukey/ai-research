# 2. Installatie in een air-gapped omgeving

**Alle stappen en commando's in dit hoofdstuk zijn niet getest.**

Dit hoofdstuk beschrijft passthrough (hele GPU's). KubeVirt, CDI, registry en netwerk zijn voor vGPU gelijk; de GPU-stappen staan dan in [hoofdstuk 5](05-gpu-delen-mig-vgpu.md).

Markering: **G** = gedocumenteerd, **A** = afgeleid. `[Bn]` verwijst naar [bronnen.md](bronnen.md).

## Architectuur

| Component | Soort | Taak |
|---|---|---|
| `virt-operator` | Deployment | Installeert en upgradet KubeVirt |
| `virt-api` | Deployment | API, webhooks, console, port-forward |
| `virt-controller` | Deployment | Maakt voor elke VM een `virt-launcher` pod |
| `virt-handler` | DaemonSet, privileged | Beheert de VM's op de node |
| `virt-launcher` | Pod per VM | libvirt en QEMU |
| CDI | Operator en pods | Importeert en kloont VM-schijven |

## Versies

| KubeVirt | Kubernetes | Bron |
|---|---|---|
| v1.10 | 1.35, 1.36, 1.37 | B5 |
| v1.9 | 1.34, 1.35, 1.36 | B8 |
| v1.8 | 1.34, 1.35 | B8 |

- De ondersteuningsmatrix [B8] vermeldde v1.10 op 8-12-2026 nog niet; de rij hierboven komt uit de release notes.
- GPU Operator 26.7 vraagt containerd 2.0 of nieuwer. **G** [B13]
- Draait er een oudere operator, upgrade die dan **eerst en apart**, en zet daarna pas VM-modus aan. **A**
- De release notes die zijn gelezen lopen tot 26.7.2. De nieuwste tag is v26.7.3; lees die notes voor je upgradet.

## Voorwaarden op de node

- Bare metal, met virtualisatie en IOMMU (Intel VT-d of AMD IOMMU) aan in de BIOS. **G** [B11]
- `intel_iommu=on` of `amd_iommu=on` op de kernel command line. **G** [B11]
- NVIDIA noemt voor passthrough ook SR-IOV aan in de BIOS. **G** [B15]
- De Kubernetes API-server staat privileged pods toe. **G** [B20]
- Staat libvirt op de host geïnstalleerd, dan kan AppArmor `virt-handler` blokkeren. Verwijder libvirt van de node. **G** [B20]

## Images en bestanden

De lijst staat als platte tekst in [voorbeelden/images.txt](voorbeelden/images.txt).

- `virt-operator` en de CDI-images komen letterlijk uit de release-manifesten. **G** [B7, B9]
- De overige KubeVirt-images zijn afgeleid uit de broncode (zelfde registry en tag). **A** [B6]
- De GPU Operator-versies komen uit `values.yaml` van tag v26.7.3. **G** [B14]
- Spiegel daarnaast alles wat je nu al gebruikt voor container-modus, in de nieuwe versie als je upgradet.

Controleer na de installatie wat er echt draait:

```bash
kubectl get pods -n kubevirt -o jsonpath='{range .items[*]}{.spec.containers[*].image}{"\n"}{end}' | sort -u
```

Kopiëren op een machine die beide registries kan bereiken, of via jullie eigen importroute:

```bash
while read -r img; do
  [[ -z "$img" || "$img" == \#* ]] && continue
  skopeo copy --all "docker://$img" "docker://registry.example.internal/${img#*/}"
done < images.txt
```

Bestanden uit GitHub-releases (mogelijk rechtstreeks te downloaden vanaf een werkplek met GitHub-toegang):

```text
github.com/kubevirt/kubevirt/releases/download/v1.10.0/kubevirt-operator.yaml
github.com/kubevirt/kubevirt/releases/download/v1.10.0/kubevirt-cr.yaml
github.com/kubevirt/kubevirt/releases/download/v1.10.0/virtctl-v1.10.0-linux-amd64
github.com/kubevirt/kubevirt/releases/download/v1.10.0/virtctl-v1.10.0-windows-amd64.exe
github.com/kubevirt/containerized-data-importer/releases/download/v1.67.0/cdi-operator.yaml
github.com/kubevirt/containerized-data-importer/releases/download/v1.67.0/cdi-cr.yaml
```

## Images omleiden in RKE2

Met een containerd-mirror hoef je de manifesten niet aan te passen. Voorbeeld van `/etc/rancher/rke2/registries.yaml`:

```yaml
mirrors:
  quay.io:
    endpoint:
      - "https://registry.example.internal"
  nvcr.io:
    endpoint:
      - "https://registry.example.internal"
```

Dit is de gewone RKE2-configuratie en is niet apart opgezocht. Pas paden aan jullie projectindeling aan (eventueel met `rewrite`). Een alternatief is `spec.imageRegistry` in de KubeVirt CR. **G** [B6]

> **Waarschuwing:** hiervoor moet RKE2 herstarten. Op een cluster met één node is de API dan even weg. Terugdraaien: oude bestand terugzetten en opnieuw herstarten.

## Cilium

Gebruikt Cilium kube-proxy replacement, zet dan `socketLB.hostNamespaceOnly=true`. De socket load balancer werkt niet voor KubeVirt-VM's; met deze instelling gebeurt de service-lookup op de interface van de pod. **G** [B21]

> **Waarschuwing:** de Cilium-agents herstarten, met een korte netwerkonderbreking. Terugdraaien: waarde weer op `false`.

## Stappen

### 1. KubeVirt en CDI

```bash
kubectl apply -f kubevirt-operator.yaml
kubectl apply -f voorbeelden/kubevirt-cr.yaml     # in plaats van de kubevirt-cr.yaml uit de release
kubectl -n kubevirt wait kv kubevirt --for condition=Available --timeout=15m
kubectl apply -f cdi-operator.yaml
kubectl apply -f cdi-cr.yaml
```

Laat in deze stap het blok `permittedHostDevices` nog weg; de waarden ken je pas na stap 3.

Terugdraaien van KubeVirt: [B26]

> **Waarschuwing:** dit verwijdert KubeVirt. Stop en verwijder eerst alle VM's en maak een back-up van de schijven. Verwijder de operator nooit vóór de CR; die blijft dan hangen in `Terminating`.

```bash
kubectl delete -n kubevirt kubevirt kubevirt --wait=true
kubectl delete apiservices v1.subresources.kubevirt.io
kubectl delete mutatingwebhookconfigurations virt-api-mutator
kubectl delete validatingwebhookconfigurations virt-operator-validator virt-api-validator
kubectl delete -f kubevirt-operator.yaml --wait=false
```

Het verwijderen van CDI is niet onderzocht.

Dit stuk raakt de GPU's nog niet. Test hier eerst een VM **zonder** GPU.

### 2. Sandbox workloads aanzetten

Voeg toe aan de values van de GPU Operator en voer de Helm-upgrade uit:

```yaml
sandboxWorkloads:
  enabled: true
  defaultWorkload: container
  mode: kubevirt
```

Nodes zonder label blijven in container-modus. **G** [B11]

### 3. Node omzetten

> **Waarschuwing:** alle GPU-containers op deze node verliezen hun GPU. Schaal ze eerst naar 0 en kondig de onderbreking aan.

Gebruik je nu MIG op deze node, zet dat dan eerst uit (`kubectl label node <node-naam> nvidia.com/mig.config=all-disabled --overwrite`) en noteer de oude waarde om terug te kunnen. Dit is een voorzorg. **A**

```bash
kubectl label node <node-naam> nvidia.com/gpu.workload.config=vm-passthrough --overwrite
kubectl get pods -n gpu-operator -w
kubectl get node <node-naam> -o json | jq '.status.allocatable | with_entries(select(.key | startswith("nvidia.com/")))'
```

Terugdraaien:

```bash
# eerst alle GPU-VM's stoppen
kubectl label node <node-naam> nvidia.com/gpu.workload.config=container --overwrite
```

Reken op een herstart van de node als een GPU aan `vfio-pci` blijft hangen. Gebruik je precompiled drivers met een vastgezette kernel, zorg dan dat het image voor de huidige kernel nog in de registry staat. **A**

### 4. Resource vrijgeven aan KubeVirt

Vul de gevonden resourcenaam en het device ID in bij `permittedHostDevices` ([kubevirt-cr.yaml](voorbeelden/kubevirt-cr.yaml)) en pas de CR opnieuw toe. Vul dezelfde naam in bij [vm-gpu.yaml](voorbeelden/vm-gpu.yaml) en [blokkeer-gpu-in-pods.yaml](voorbeelden/blokkeer-gpu-in-pods.yaml).

### 5. Golden image voor de VM

1. Neem een Ubuntu cloud image (qcow2).
2. Installeer daarin een NVIDIA datacenter-driver die H200 ondersteunt, `qemu-guest-agent` en wat onderzoekers nodig hebben.
3. Verpak de schijf als container-image en push die naar de interne registry. **G** [B10]

```dockerfile
FROM scratch
ADD --chown=107:107 ubuntu-gpu.qcow2 /disk/
```

4. Importeer hem in de namespace `vm-images` (eerst aanmaken met `kubectl create namespace vm-images`):

```yaml
apiVersion: cdi.kubevirt.io/v1beta1
kind: DataVolume
metadata:
  name: ubuntu-gpu-golden
  namespace: vm-images
spec:
  source:
    registry:
      url: "docker://registry.example.internal/vm-images/ubuntu-gpu:2026.12"
  storage:
    resources:
      requests:
        storage: 50Gi
---
apiVersion: cdi.kubevirt.io/v1beta1
kind: DataSource
metadata:
  name: ubuntu-gpu-golden
  namespace: vm-images
spec:
  source:
    pvc:
      name: ubuntu-gpu-golden
      namespace: vm-images
```

Voor een registry met eigen CA of inloggegevens zijn `certConfigMap` en `secretRef` nodig onder `registry`.

### 6. Rechten, netwerk en VM

Vul eerst `<onderzoeker>` in `rbac-onderzoeker.yaml` in.

```bash
kubectl apply -f voorbeelden/rbac-onderzoeker.yaml
kubectl apply -f voorbeelden/networkpolicy.yaml
kubectl apply -f voorbeelden/blokkeer-gpu-in-pods.yaml
kubectl -n onderzoek-voorbeeld create secret generic onderzoeker-ssh-key --from-file=key1=<publieke-sleutel>.pub
kubectl apply -f voorbeelden/vm-gpu.yaml
virtctl -n onderzoek-voorbeeld start werkstation
```

Controleer in de VM met `nvidia-smi`. Blijft het klonen van de schijf hangen, kijk dan eerst naar de NetworkPolicy (zie Aandachtspunten).

## Aandachtspunten

- **Grote GPU-BAR's.** Bij H100-klasse GPU's zijn met andere hypervisors problemen gemeld waarbij de firmware van de VM te weinig 64-bit adresruimte reserveert. Symptoom in de VM: `dmesg` meldt dat een BAR niet is toegewezen of `BAR0 is 0M`. Gebruik UEFI en `cpu.model: host-passthrough`. Niet geverifieerd voor KubeVirt. [B23]
- **Geheugen.** VFIO zet het volledige VM-geheugen vast, dus reken zonder overcommit. Algemene werking van VFIO, niet apart geverifieerd.
- **Prestaties.** Vaste CPU's, hugepages en NUMA-uitlijning kunnen helpen. Niet onderzocht; meet eerst.
- **Opslag.** Elke VM heeft een eigen schijf van de grootte van de golden image of meer. Controleer of de StorageClass klonen aankan.
- **Default-deny en CDI.** Importeren of klonen start hulppods. Blijft een DataVolume hangen, kijk dan of de NetworkPolicy die pods blokkeert. **A**
