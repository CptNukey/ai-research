# NIET GETEST (het image is niet gebouwd; de Python-pakketten zijn wel opgelost, zie 03-airgapped.md).
# Eén image voor notebooks en trainingsjobs, zodat code in beide hetzelfde doet.
#
# Bouwen op een machine met internet (conda-forge en PyPI nodig), daarna scannen,
# overzetten en in het interne registry zetten:
#   docker build -t registry.example.internal/onderzoek/pytorch-notebook:2.14.1-1 .
FROM quay.io/jupyter/minimal-notebook:da72cd141e19

# Chart 4.4.5 draait JupyterHub 5.5.5; dit basisimage bevat al 6.2.0.
RUN mamba install --yes 'jupyterhub-singleuser=5.*' && mamba clean --all -f -y

# De Linux-wheels van torch 2.14.1 op PyPI zijn gebouwd met CUDA 13.0 (driver 580 of nieuwer).
RUN pip install --no-cache-dir torch==2.14.1 torchvision==0.29.1

COPY --chown=${NB_UID}:${NB_GID} train.py infer.py /opt/voorbeelden/

# Bewust geen NVIDIA_VISIBLE_DEVICES: welke GPU de container krijgt, bepaalt Kubernetes.
