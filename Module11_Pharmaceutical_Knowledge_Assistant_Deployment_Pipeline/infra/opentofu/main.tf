# OpenTofu (open-source Terraform) — the same deployment as k8s/*.yaml, but as declarative infrastructure-as-code.
#   cd infra/opentofu && tofu init && tofu plan -var image=sop-assistant:1.0.0 && tofu apply -var image=sop-assistant:1.0.0
# Requires a running cluster (kind) and ~/.kube/config pointing at it.

terraform {
  required_version = ">= 1.6"
  required_providers {
    kubernetes = { source = "hashicorp/kubernetes", version = "~> 2.31" }
  }
}

variable "kube_context" {
  type    = string
  default = "kind-pharma"
}
variable "image" {
  type        = string
  description = "Container image, e.g. ghcr.io/<owner>/sop-assistant:<git-sha>"
}
variable "replicas" {
  type    = number
  default = 2
}
variable "llm_provider" {
  type    = string
  default = "mock"
}

provider "kubernetes" {
  config_path    = "~/.kube/config"
  config_context = var.kube_context
}

resource "kubernetes_namespace" "app" {
  metadata { name = "sop-assistant-tofu" }
}

resource "kubernetes_config_map" "cfg" {
  metadata {
    name      = "sop-assistant-config"
    namespace = kubernetes_namespace.app.metadata[0].name
  }
  data = { LLM_PROVIDER = var.llm_provider, MIN_SCORE = "1.5", LOG_LEVEL = "INFO" }
}

resource "kubernetes_deployment" "app" {
  metadata {
    name      = "sop-assistant"
    namespace = kubernetes_namespace.app.metadata[0].name
    labels    = { app = "sop-assistant" }
  }
  spec {
    replicas = var.replicas
    selector { match_labels = { app = "sop-assistant" } }
    template {
      metadata { labels = { app = "sop-assistant" } }
      spec {
        security_context {
          run_as_non_root = true
          run_as_user     = 10001
        }
        container {
          name  = "app"
          image = var.image
          port { container_port = 8000 }
          env_from {
            config_map_ref { name = kubernetes_config_map.cfg.metadata[0].name }
          }
          resources {
            requests = { cpu = "100m", memory = "128Mi" }
            limits   = { cpu = "500m", memory = "256Mi" }
          }
          readiness_probe {
            http_get {
              path = "/ready"
              port = 8000
            }
          }
          liveness_probe {
            http_get {
              path = "/health"
              port = 8000
            }
            initial_delay_seconds = 10
          }
        }
      }
    }
  }
}

resource "kubernetes_service" "app" {
  metadata {
    name      = "sop-assistant"
    namespace = kubernetes_namespace.app.metadata[0].name
  }
  spec {
    selector = { app = "sop-assistant" }
    port {
      port        = 80
      target_port = 8000
    }
  }
}

output "namespace" { value = kubernetes_namespace.app.metadata[0].name }
