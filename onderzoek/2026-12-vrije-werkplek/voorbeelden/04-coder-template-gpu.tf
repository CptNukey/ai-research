# NIET GETEST: niet uitgevoerd met Terraform en niet op een Coder-server geprobeerd.
# Alleen de syntaxis is gecontroleerd (HCL-parser). Gebaseerd op de voorbeeldtemplate
# `examples/templates/kubernetes` van Coder v2.40.1; de verschillen staan hieronder.
#
# Verschillen met het voorbeeld van Coder:
# - Parameter `gpu`: geen GPU of een MIG-slice. De naam van de resource is de waarde van de keuze.
# - Geen code-server-download bij het starten (air-gapped): code-server moet in het image zitten.
# - Pod voldoet aan Pod Security 'restricted' (geen root, geen rechten verhogen, alle capabilities weg).
# - Image, namespace en opslagklasse zijn variabelen met plaatshouders.
#
# Wat je in een air-gapped omgeving nodig hebt: zie het kopje "Wat je nodig hebt zonder internet"
# in de README van dit onderzoek. Pin in `required_providers` de exacte versies die in je
# Terraform-mirror staan.

terraform {
  required_providers {
    coder = {
      source = "coder/coder"
    }
    kubernetes = {
      source = "hashicorp/kubernetes"
    }
  }
}

provider "coder" {}

provider "kubernetes" {
  # Coder draait als pod op hetzelfde cluster: gebruik het service account van de pod.
  config_path = null
}

variable "namespace" {
  type        = string
  description = "Namespace voor de werkplekken. Moet al bestaan (zie 05-namespace-vrije-werkplekken.yaml)."
  default     = "vrije-werkplekken"
}

variable "image" {
  type        = string
  description = "Werkplek-image uit het interne register. Moet curl of wget bevatten en code-server in /opt/code-server."
  default     = "registry.example.internal/onderzoek/werkplek:1.0.0"
}

variable "home_storage_class" {
  type        = string
  description = "Opslagklasse voor de home-volume. Leeg is de standaardklasse van het cluster."
  default     = ""
}

data "coder_parameter" "cpu" {
  name         = "cpu"
  display_name = "CPU"
  description  = "Aantal CPU-kernen (limiet)"
  type         = "number"
  default      = "4"
  mutable      = true
  option {
    name  = "2 kernen"
    value = "2"
  }
  option {
    name  = "4 kernen"
    value = "4"
  }
  option {
    name  = "8 kernen"
    value = "8"
  }
}

data "coder_parameter" "memory" {
  name         = "memory"
  display_name = "Geheugen"
  description  = "Geheugen in GB (limiet)"
  type         = "number"
  default      = "16"
  mutable      = true
  option {
    name  = "8 GB"
    value = "8"
  }
  option {
    name  = "16 GB"
    value = "16"
  }
  option {
    name  = "32 GB"
    value = "32"
  }
}

data "coder_parameter" "gpu" {
  name         = "gpu"
  display_name = "GPU"
  description  = "Een stuk van een GPU. De slice is pas vrij als je de werkplek stopt."
  default      = "none"
  mutable      = true
  option {
    name  = "Geen GPU"
    value = "none"
  }
  option {
    name  = "GPU klein (18 GB)"
    value = "nvidia.com/mig-1g.18gb"
  }
  option {
    name  = "GPU middel (35 GB)"
    value = "nvidia.com/mig-2g.35gb"
  }
}

data "coder_parameter" "home_disk_size" {
  name         = "home_disk_size"
  display_name = "Grootte van je home"
  description  = "Grootte in GB. Kan later niet meer veranderd worden."
  type         = "number"
  default      = "50"
  mutable      = false
  validation {
    min = 10
    max = 500
  }
}

data "coder_workspace" "me" {}
data "coder_workspace_owner" "me" {}

locals {
  prefix = "coder-${data.coder_workspace.me.id}"

  # Leeg bij "none", anders precies één item: { "nvidia.com/mig-1g.18gb" = "1" }.
  gpu_limits = {
    for naam in compact([data.coder_parameter.gpu.value == "none" ? "" : data.coder_parameter.gpu.value]) :
    naam => "1"
  }

  labels = {
    "app.kubernetes.io/name"     = "coder-workspace"
    "app.kubernetes.io/instance" = "coder-workspace-${data.coder_workspace.me.id}"
    "app.kubernetes.io/part-of"  = "coder"
    "com.coder.resource"         = "true"
    "com.coder.workspace.id"     = data.coder_workspace.me.id
    "com.coder.workspace.name"   = data.coder_workspace.me.name
    "com.coder.user.id"          = data.coder_workspace_owner.me.id
    "com.coder.user.username"    = data.coder_workspace_owner.me.name
  }
}

resource "coder_agent" "main" {
  os   = "linux"
  arch = "amd64"

  # code-server zit in het image; er wordt niets gedownload.
  startup_script = <<-EOT
    set -e
    if [ -x /opt/code-server/bin/code-server ]; then
      /opt/code-server/bin/code-server --auth none --port 13337 >/tmp/code-server.log 2>&1 &
    fi
  EOT

  metadata {
    display_name = "CPU-gebruik"
    key          = "0_cpu_usage"
    script       = "coder stat cpu"
    interval     = 10
    timeout      = 1
  }

  metadata {
    display_name = "Geheugengebruik"
    key          = "1_ram_usage"
    script       = "coder stat mem"
    interval     = 10
    timeout      = 1
  }

  metadata {
    display_name = "Home-volume"
    key          = "2_home_disk"
    script       = "coder stat disk --path $${HOME}"
    interval     = 60
    timeout      = 1
  }
}

resource "coder_app" "code-server" {
  agent_id     = coder_agent.main.id
  slug         = "code-server"
  display_name = "code-server"
  url          = "http://localhost:13337?folder=/home/coder"
  subdomain    = false
  share        = "owner"

  healthcheck {
    url       = "http://localhost:13337/healthz"
    interval  = 3
    threshold = 10
  }
}

resource "kubernetes_persistent_volume_claim_v1" "home" {
  metadata {
    name      = "${local.prefix}-home"
    namespace = var.namespace
    labels    = local.labels
  }
  wait_until_bound = false
  spec {
    access_modes       = ["ReadWriteOnce"]
    storage_class_name = var.home_storage_class == "" ? null : var.home_storage_class
    resources {
      requests = {
        storage = "${data.coder_parameter.home_disk_size.value}Gi"
      }
    }
  }
}

resource "kubernetes_deployment_v1" "main" {
  count            = data.coder_workspace.me.start_count
  wait_for_rollout = false
  depends_on       = [kubernetes_persistent_volume_claim_v1.home]

  metadata {
    name      = local.prefix
    namespace = var.namespace
    labels    = local.labels
  }

  spec {
    replicas = 1
    selector {
      match_labels = local.labels
    }
    strategy {
      type = "Recreate"
    }

    template {
      metadata {
        labels = local.labels
      }
      spec {
        security_context {
          run_as_user     = 1000
          run_as_group    = 1000
          fs_group        = 1000
          run_as_non_root = true
          seccomp_profile {
            type = "RuntimeDefault"
          }
        }

        container {
          name              = "werkplek"
          image             = var.image
          image_pull_policy = "IfNotPresent"
          command           = ["sh", "-c", coder_agent.main.init_script]

          security_context {
            allow_privilege_escalation = false
            capabilities {
              drop = ["ALL"]
            }
          }

          env {
            name  = "CODER_AGENT_TOKEN"
            value = coder_agent.main.token
          }
          # Pakketten komen van de interne index.
          env {
            name  = "PIP_INDEX_URL"
            value = "https://pypi.example.internal/simple"
          }
          env {
            name  = "HF_HUB_OFFLINE"
            value = "1"
          }

          resources {
            requests = {
              cpu    = "500m"
              memory = "2Gi"
            }
            limits = merge(
              {
                cpu    = data.coder_parameter.cpu.value
                memory = "${data.coder_parameter.memory.value}Gi"
              },
              local.gpu_limits
            )
          }

          volume_mount {
            mount_path = "/home/coder"
            name       = "home"
            read_only  = false
          }
          # Gedeeld geheugen voor DataLoader-processen.
          volume_mount {
            mount_path = "/dev/shm"
            name       = "dshm"
          }
        }

        volume {
          name = "home"
          persistent_volume_claim {
            claim_name = kubernetes_persistent_volume_claim_v1.home.metadata[0].name
            read_only  = false
          }
        }
        volume {
          name = "dshm"
          empty_dir {
            medium     = "Memory"
            size_limit = "8Gi"
          }
        }
      }
    }
  }
}
