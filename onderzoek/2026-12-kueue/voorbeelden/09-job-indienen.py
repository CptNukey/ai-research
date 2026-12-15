"""Een Job bij Kueue indienen vanuit een notebook, met de Python-client van Kubernetes.

Kueue v0.21.1. Het patroon (Job met queue-label en `suspend`, ingediend met de Python-client) komt uit
de Kueue-documentatie "Run Jobs Using Python", die kubeconfig gebruikt. Het in-cluster aanmelden
voor een notebook is een aanpassing. NIET getest op een cluster. De manifestopbouw is wel gevalideerd tegen het schema van Kubernetes.

Vereist 09-job-vanuit-notebook.yaml (serviceaccount en rechten) en het pakket `kubernetes`
in de notebook-image. Gebruik in een notebook:

    from importlib import import_module
    j = import_module("09-job-indienen")
    print(j.dien_in("onderzoek-<team>", "registry.example.internal/pytorch:<tag>",
                    ["python", "/werk/train.py", "--hervat-vanaf-checkpoint"]))

Dit script beperkt niets. Wie het serviceaccount-token heeft, kan met de client elke Job maken
die de Role toestaat. De rechten zitten in de Role, niet in dit script.

De Job ziet de home-map van het notebook niet: een volume claim hoort bij één namespace.
Zet code en data op een volume in de teamnamespace, of gebruik gedeelde opslag.
"""


def maak_job(namespace, image, command, queue="onderzoek", prioriteit="batch",
             slice_naam="nvidia.com/mig-3g.71gb", prefix="training-"):
    """Geeft het manifest van een Job die via de LocalQueue `queue` wacht op een slice."""
    return {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {
            "generateName": prefix,
            "namespace": namespace,
            "labels": {
                "kueue.x-k8s.io/queue-name": queue,
                "kueue.x-k8s.io/priority-class": prioriteit,
            },
        },
        "spec": {
            # Kueue houdt de Job vast tot er quota is en start hem dan zelf.
            "suspend": True,
            "backoffLimit": 0,
            "ttlSecondsAfterFinished": 86400,
            "template": {
                "spec": {
                    "restartPolicy": "Never",
                    "automountServiceAccountToken": False,
                    # Past in een namespace met Pod Security `restricted`.
                    "securityContext": {
                        "runAsNonRoot": True,
                        "runAsUser": 1000,
                        "runAsGroup": 100,
                        "seccompProfile": {"type": "RuntimeDefault"},
                    },
                    "containers": [
                        {
                            "name": "train",
                            "image": image,
                            "command": command,
                            "securityContext": {
                                "allowPrivilegeEscalation": False,
                                "capabilities": {"drop": ["ALL"]},
                            },
                            "resources": {
                                "requests": {"cpu": "8", "memory": "32Gi"},
                                "limits": {"memory": "32Gi", slice_naam: 1},
                            },
                        }
                    ],
                }
            },
        },
    }


def dien_in(namespace, image, command, **opties):
    """Dient de Job in en geeft zijn naam terug."""
    from kubernetes import client, config

    config.load_incluster_config()
    job = client.BatchV1Api().create_namespaced_job(namespace, maak_job(namespace, image, command, **opties))
    return job.metadata.name


def toestand(namespace, naam):
    """Geeft (actief, geslaagd, mislukt) van een Job. Een wachtende Job heeft nog niets gestart."""
    from kubernetes import client, config

    config.load_incluster_config()
    s = client.BatchV1Api().read_namespaced_job_status(naam, namespace).status
    return (s.active or 0, s.succeeded or 0, s.failed or 0)
