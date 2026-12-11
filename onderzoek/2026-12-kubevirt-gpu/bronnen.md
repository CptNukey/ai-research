# Bronnen

Bronnen B1 tot en met B45 zijn geraadpleegd op 2026-12-08, B46 tot en met B51 op 2026-12-11. Bij B29, B32 en B45 staat ook de tweede leesdatum. Van sommige webpagina's is een opgeslagen kopie gelezen van eerder in 2026; die datum staat erbij. Staat er "alleen fragment", dan is niet de hele pagina gelezen.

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
| B11 | NVIDIA: GPU Operator with KubeVirt | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-kubevirt.html | 2026-12-08 (kopie van 20-10) | Werkwijze, beperkingen, eigen vGPU-configuratie |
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
| B27 | NVIDIA AI Enterprise 8.2: Hopper H200 vGPU-types | https://docs.nvidia.com/ai-enterprise/release-8/latest/infra-software/vgpu/reference/hopper-h200.html | 2026-12-08 (kopie van 24-10) | MIG-backed en time-sliced formaten |
| B28 | NVIDIA AI Enterprise 8: vGPU overview | https://docs.nvidia.com/ai-enterprise/release-8/latest/infra-software/vgpu/overview.html | 2026-12-08 (alleen fragment via zoekresultaat) | Time-sliced MIG-backed alleen op RTX PRO |
| B29 | NVIDIA AI Enterprise 9: MIG-backed vGPU | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/features/mig-backed-vgpu.html | 2026-12-08 (alleen fragment via zoekresultaat); 2026-12-11 hele pagina gelezen | Hardware-isolatie, Windows-beperking, gemengde MIG-backed formaten, live migratie |
| B30 | NVIDIA AI Enterprise 7: vGPU for Compute features | https://docs.nvidia.com/ai-enterprise/release-7/latest/infra-software/vgpu/features.html | 2026-12-08 (alleen fragment via zoekresultaat) | Geen P2P bij MIG-backed |
| B31 | NVIDIA AI Enterprise 8: licensing | https://docs.nvidia.com/ai-enterprise/release-8/latest/infra-software/vgpu/licensing.html | 2026-12-08 (kopie van 27-10) | Gedrag zonder licentie |
| B32 | NVIDIA AI Enterprise 9: licensing | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/licensing.html | 2026-12-08 (alleen fragment via zoekresultaat); 2026-12-11 hele pagina gelezen | Telling van licenties; de pagina is hierover tegenstrijdig |
| B33 | NVIDIA Delegated License Service 2.1.0; client licensing guide | https://docs.nvidia.com/license-system/dls/2.1.0/nvidia-dls-user-guide/index.html en https://docs.nvidia.com/vgpu/latest/grid-licensing-user-guide/configuring-nls-licensed-client.html | 2026-12-08 (alleen fragmenten via zoekresultaat) | DLS, node-locked, token |
| B34 | NVIDIA H200-productpagina; Lenovo Press H200 | https://www.nvidia.com/en-us/data-center/h200/ en https://lenovopress.lenovo.com/lp1944-nvidia-hgx-h200-141gb-gpu en https://www.nvidia.com/es-la/data-center/activate-license/ | 2026-12-08 | Licentie bij H200 NVL, niet bij HGX |
| B35 | NVIDIA AI Enterprise 9.0 en 9.1 support matrix | https://docs.nvidia.com/ai-enterprise/release-9/latest/support/support-matrix-9/9.0.html en https://docs.nvidia.com/ai-enterprise/release-9/latest/support/support-matrix-9/9.1.html | 2026-12-08 | Hypervisors, driverversies, monitoring |
| B36 | NVIDIA vGPU user guide: installing and configuring the vGPU Manager | https://docs.nvidia.com/vgpu/latest/grid-vgpu-user-guide/installing-configuring-grid-vgpu.html | 2026-12-08 (kopie van 19-10) | vGPU aanmaken en verwijderen via sysfs |
| B37 | NVIDIA AI Enterprise 8: host MIG provisioning | https://docs.nvidia.com/ai-enterprise/release-8/latest/infra-software/vgpu/configuration/host-mig-provisioning.html | 2026-12-08 | MIG-commando's op de host |
| B38 | NVIDIA MIG user guide: getting started | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/getting-started-with-mig.html | 2026-12-08 (kopie van 27-10) | Niet persistent op Hopper, slices verwijderen |
| B39 | NVIDIA vGPU 20.0 user guide: bekende beperkingen | https://docs.nvidia.com/vgpu/20.0/grid-vgpu-user-guide/ | 2026-12-08 (alleen fragment via zoekresultaat) | HWE-kernel op 22.04 |
| B40 | NVIDIA gpu-driver-container, `vgpu-manager/` (commit 86e09d3) | https://github.com/NVIDIA/gpu-driver-container/tree/main/vgpu-manager | 2026-12-08 | Image bouwen, pakketten bij het starten, VF's |
| B41 | NVIDIA vGPU Device Manager, tag v0.5.2 | https://github.com/NVIDIA/vgpu-device-manager/tree/v0.5.2 | 2026-12-08 | Alleen mdev; formaatnamen; MIG-configuratie en regels voor gemengde types |
| B42 | NVIDIA KubeVirt GPU device plugin, tag v1.6.1 | https://github.com/NVIDIA/kubevirt-gpu-device-plugin/tree/v1.6.1 | 2026-12-08 | Ondersteunde drivers; een plugin per vGPU-type |
| B43 | Ubuntu-supportpagina van een serverfabrikant (HPE) | https://www.hpe.com/ca/en/collaterals/collateral.a50010868enw.html | 2026-12-08 (alleen fragment via zoekresultaat) | Minimale kernel voor nieuwe CPU's |
| B44 | gVisor: GPU support | https://gvisor.dev/docs/user_guide/gpu | 2026-12-08 | Geen MIG |
| B45 | OpenStack charm guide: vGPU met SR-IOV | https://docs.openstack.org/charm-guide/latest/admin/vgpu-sriov.html | 2026-12-08 (alleen fragment via zoekresultaat); 2026-12-11 hele pagina gelezen | Tegenspraak over 22.04 met HWE; zegt dat MIG daar niet ondersteund wordt |
| B46 | NVIDIA AI Enterprise 9: Hopper H200 vGPU-types | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/reference/hopper-h200.html | 2026-12-11 | Typenamen en maxima per GPU in release 9 |
| B47 | NVIDIA AI Enterprise 9: heterogeneous vGPU | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/features/heterogeneous-vgpu.html | 2026-12-11 | Schedulers bij gemengde groottes |
| B48 | NVIDIA AI Enterprise 9: host MIG provisioning | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/configuration/host-mig-provisioning.html | 2026-12-11 | MIG per GPU aan of uit, volgorde van de stappen |
| B49 | NVIDIA vGPU 21.0 user guide: installing and configuring the vGPU Manager | https://docs.nvidia.com/vgpu/21.0/grid-vgpu-user-guide/installing-configuring-grid-vgpu.html | 2026-12-11 (hele pagina, in drie delen) | MIG uitzetten, `mdevctl` en MIG-backed, gemengde modus na herstart |
| B50 | NVIDIA AI Enterprise 9: vGPU overview | https://docs.nvidia.com/ai-enterprise/release-9/latest/infra-software/vgpu/overview.html | 2026-12-11 (deel van de pagina) | vGPU-modi, time-sliced MIG-backed alleen op RTX PRO |
| B51 | NVIDIA GPU Operator, tag v26.7.3 (commit dd9e434) | https://github.com/NVIDIA/gpu-operator/tree/v26.7.3 | 2026-12-11 | Standaardconfiguratie van de vGPU Device Manager met H200-types, veldnamen in de `ClusterPolicy`, gedrag bij een eigen ConfigMap |
