# Bronnen

Alle bronnen geraadpleegd op 2026-12-08. Van sommige webpagina's is een opgeslagen kopie gelezen van eerder in 2026; die datum staat erbij.

| Nr | Bron | URL | Geraadpleegd | Gebruikt voor |
|---|---|---|---|---|
| B1 | KubeVirt v1.10.0 changelog | https://kubevirt.io/2026/changelog-v1.10.0.html | 2026-12-08 | Releasedatum, DRA, port-forward, CVE-2026-13318 |
| B2 | KubeVirt user guide: host devices | https://github.com/kubevirt/user-guide/blob/main/docs/compute/host-devices.md | 2026-12-08 (commit van 07-12) | Passthrough, `permittedHostDevices` |
| B3 | KubeVirt user guide: DRA GPU | https://github.com/kubevirt/user-guide/blob/main/docs/compute/dra_gpu.md | 2026-12-08 | DRA-status |
| B4 | KubeVirt user guide: authorization | https://github.com/kubevirt/user-guide/blob/main/docs/cluster_admin/authorization.md | 2026-12-08 | Standaardrollen, aggregatie |
| B5 | KubeVirt user guide: release notes | https://github.com/kubevirt/user-guide/blob/main/docs/release_notes.md | 2026-12-08 | Kubernetes-versies voor v1.10 |
| B6 | KubeVirt broncode, tag v1.10.0 | https://github.com/kubevirt/kubevirt/tree/v1.10.0 | 2026-12-08 | RBAC, feature gates, seccomp, images, CRD-schema's |
| B7 | KubeVirt release-manifest v1.10.0 | https://github.com/kubevirt/kubevirt/releases/download/v1.10.0/kubevirt-operator.yaml | 2026-12-08 | Operator-image, Pod Security-label |
| B8 | KubeVirt ondersteuningsmatrix | https://github.com/kubevirt/sig-release/blob/main/releases/k8s-support-matrix.md | 2026-12-08 | Kubernetes-versies v1.8 en v1.9 |
| B9 | CDI release-manifest v1.67.0 | https://github.com/kubevirt/containerized-data-importer/releases/download/v1.67.0/cdi-operator.yaml | 2026-12-08 | CDI-images |
| B10 | CDI documentatie: RBAC en import uit registry (en containerDisk in de user guide) | https://github.com/kubevirt/containerized-data-importer/tree/v1.67.0/doc | 2026-12-08 | Klonen, schijf-images |
| B11 | NVIDIA: GPU Operator with KubeVirt | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-kubevirt.html | 2026-12-08 (kopie van 20-10) | Werkwijze, beperkingen |
| B12 | NVIDIA: GPU Operator platform support | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/platform-support.html | 2026-12-08 (kopie van 26-10) | OS- en vGPU-ondersteuning |
| B13 | NVIDIA: GPU Operator release notes | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/release-notes.html | 2026-12-08 (kopie van 27-10, deels gelezen) | 26.7-wijzigingen |
| B14 | GPU Operator broncode, tag v26.7.3 | https://github.com/NVIDIA/gpu-operator/tree/v26.7.3 | 2026-12-08 | Componenten per modus, versies |
| B15 | NVIDIA vGPU 21.0 user guide: pass-through | https://docs.nvidia.com/vgpu/21.0/grid-vgpu-user-guide/using-gpu-pass-through.html | 2026-12-08 | NVLink, monitoring, BIOS |
| B16 | NVIDIA vGPU release notes voor Ubuntu (20.0–20.2) | https://docs.nvidia.com/vgpu/latest/pdf/grid-vgpu-release-notes-ubuntu.pdf | 2026-12-08 | XID 74 |
| B17 | NVIDIA blog: H200 NVL; product brief | https://developer.nvidia.com/blog/deploying-nvidia-h200-nvl-at-scale-with-new-enterprise-reference-architecture/ en https://dam-cdn.nvd.orangelogic.com/AssetLink/7n7vya4684sdccfyy6kv37ek5lw702h7.pdf | 2026-12-08 | NVLink-bruggen, 7 MIG-instances |
| B18 | NVIDIA Fabric Manager user guide | https://docs.nvidia.com/datacenter/tesla/fabric-manager-user-guide/index.html | 2026-12-08 | HGX-virtualisatie |
| B19 | NVIDIA DRA driver: KubeVirt VFIO-gids (ontwikkelbranch) | https://github.com/kubernetes-sigs/dra-driver-nvidia-gpu/blob/main/site/content/docs/guides/gpu-allocation/kubevirt-vfio-gpu-passthrough.md | 2026-12-08 | DRA-beperkingen |
| B20 | KubeVirt user guide: installatie | https://github.com/kubevirt/user-guide/blob/main/docs/cluster_admin/installation.md | 2026-12-08 | Voorwaarden, AppArmor |
| B21 | Cilium: kube-proxy replacement | https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/ | 2026-12-08 | `socketLB.hostNamespaceOnly` |
| B22 | NVIDIA blog: confidential computing op H100 | https://developer.nvidia.com/blog/confidential-computing-on-h100-gpus-for-secure-and-trustworthy-ai/ | 2026-12-08 | Firmwarebeveiliging Hopper |
| B23 | Meldingen over grote BAR's (community, geen officiële bron) | https://forum.proxmox.com/threads/pci-passthrough-bar-0-errors-debugging.164990/ en https://edk2.groups.io/g/devel/topic/109651206 | 2026-12-08 | Aandachtspunt installatie |
| B24 | KubeVirt user guide: NetworkPolicy | https://github.com/kubevirt/user-guide/blob/main/docs/network/networkpolicy.md | 2026-12-08 | Netwerkisolatie |
| B25 | CVE-meldingen (NVD, OpenCVE, Strix) | https://nvd.nist.gov/vuln/detail/CVE-2026-13201 · https://nvd.nist.gov/vuln/detail/CVE-2026-13208 · https://app.opencve.io/cve/CVE-2026-13218 · https://www.strix.ai/cve/CVE-2026-13622 | 2026-12-08 | Kwetsbaarheden |
| B26 | KubeVirt user guide: updating and deletion | https://github.com/kubevirt/user-guide/blob/main/docs/cluster_admin/updating_and_deletion.md | 2026-12-08 | KubeVirt verwijderen |
