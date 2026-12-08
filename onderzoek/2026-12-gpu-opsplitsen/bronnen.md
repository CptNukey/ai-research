# Bronnen

"kopie van" is de datum waarop de zoekdienst de opgehaalde pagina had opgeslagen. "alleen fragment" betekent dat alleen een stuk via een zoekresultaat is gelezen.

| Nr | Bron | URL | Geraadpleegd | Gebruikt voor |
|---|---|---|---|---|
| B1 | NVIDIA MIG user guide: supported profiles | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/supported-mig-profiles.html | 2026-12-08 (kopie van 26-10) | H200-profielen en aantallen |
| B2 | NVIDIA MIG user guide: getting started | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/getting-started-with-mig.html | 2026-12-08 (kopie van 27-10) | Niet persistent na reboot |
| B3 | NVIDIA MIG user guide: deployment considerations | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/deployment-considerations.html | 2026-12-08 | NCCL, grafisch, profiling |
| B4 | NVIDIA MIG user guide: device names en CUDA | https://docs.nvidia.com/datacenter/tesla/mig-user-guide/latest/mig-device-names.html | 2026-12-08 (kopie van 26-10) | Meerdere slices per proces |
| B5 | NVIDIA GPU Operator: GPU Operator with MIG | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-operator-mig.html | 2026-12-08 | Strategieën, ConfigMap, toepassen |
| B6 | NVIDIA GPU Operator: time-slicing | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/gpu-sharing.html | 2026-12-08 (kopie van 26-10) | Configuratie en beperkingen |
| B7 | NVIDIA GPU Operator: release notes 26.7.0–26.7.2 | https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/release-notes.html | 2026-12-08 (kopie van 27-10) | DRA via `GPUCluster`, bekende problemen |
| B8 | NVIDIA gpu-operator, tag v26.7.3 (`values.yaml`, `assets/`, `controllers/`, `internal/state/`) | https://github.com/NVIDIA/gpu-operator/tree/v26.7.3 | 2026-12-08 | Standaardwaarden, versies, MIG-configuraties, CDI, onderdelen van `GPUCluster` |
| B9 | NVIDIA mig-parted / MIG Manager, tag v0.15.2 | https://github.com/NVIDIA/mig-parted/tree/v0.15.2 | 2026-12-08 | Gedrag bij toepassen en herstarten |
| B10 | NVIDIA k8s-device-plugin, tag v0.20.2 (README) | https://github.com/NVIDIA/k8s-device-plugin/tree/v0.20.2 | 2026-12-08 | Time-slicing, MPS, MIG-strategie |
| B11 | NVIDIA container toolkit, tag v1.20.2 (broncode) | https://github.com/NVIDIA/nvidia-container-toolkit/tree/v1.20.2 | 2026-12-08 | Standaardwaarde en verwerking van `NVIDIA_VISIBLE_DEVICES` |
| B12 | NVIDIA security bulletin: Container Toolkit, 13 januari 2025 | https://nvidia.custhelp.com/app/answers/detail/a_id/5599 | 2026-12-08 (alleen fragment) | Omzeilen van de device plugin, maatregel |
| B13 | RKE2-documentatie: GPU Operators | https://docs.rke2.io/add-ons/gpu_operators | 2026-12-08 | Herstart bij toolkit, CDI, DRA experimenteel |
| B14 | NVIDIA DRA driver, tag v0.5.1 (documentatie, chart, demo's) | https://github.com/kubernetes-sigs/dra-driver-nvidia-gpu/tree/v0.5.1 | 2026-12-08 | Functies, feature gates, installatie, voorbeelden |
| B15 | Kubernetes-documentatie, commit 91e8a7c van `kubernetes/website`: feature gates en resource quotas | https://kubernetes.io/docs/concepts/policy/resource-quotas/ en https://kubernetes.io/docs/reference/command-line-tools-reference/feature-gates/ | 2026-12-08 | Stand van DRA-onderdelen, quota |
| B16 | Kueue v0.21.0: Dynamic Resource Allocation | https://github.com/kubernetes-sigs/kueue/tree/v0.21.0 | 2026-12-08 | Quota en wachtrij met DRA |
| B17 | HAMi, tag v2.11.1 (README, chart, broncode) | https://github.com/Project-HAMi/HAMi/tree/v2.11.1 | 2026-12-08 | Werking van HAMi |
| B18 | KAI Scheduler, tag v0.19.1: GPU sharing | https://github.com/kai-scheduler/KAI-Scheduler/tree/v0.19.1/docs/gpu-sharing | 2026-12-08 | Werking van KAI |
| B19 | Zero to JupyterHub, versie 4.4.5 | https://github.com/jupyterhub/zero-to-jupyterhub-k8s/tree/4.4.5 | 2026-12-08 | `profileList`, `cull` |
| B20 | NVIDIA DCGM exporter | https://docs.nvidia.com/datacenter/cloud-native/gpu-telemetry/latest/dcgm-exporter.html | 2026-12-08 (alleen fragment) | Rapportage per GPU instance |
| B21 | gVisor: GPU support | https://gvisor.dev/docs/user_guide/gpu | 2026-12-08 | Geen MIG |
