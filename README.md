# AWS EKS GitOps Platform

[![CI](https://github.com/rronss/aws-eks-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/rronss/aws-eks-platform/actions/workflows/ci.yml) ![AWS](https://img.shields.io/badge/AWS-EKS_%7C_RDS_%7C_ECR_%7C_VPC-232F3E?style=flat-square&logo=amazonwebservices&logoColor=white) ![Terraform](https://img.shields.io/badge/Terraform-modules-7B42BC?style=flat-square&logo=terraform&logoColor=white) ![Kubernetes](https://img.shields.io/badge/Kubernetes-1.35-326CE5?style=flat-square&logo=kubernetes&logoColor=white) ![Helm](https://img.shields.io/badge/Helm-charts-0F1689?style=flat-square&logo=helm&logoColor=white) ![ArgoCD](https://img.shields.io/badge/ArgoCD-GitOps-EF7B4D?style=flat-square&logo=argo&logoColor=white)

Production-style AWS platform for deploying and operating applications on Kubernetes using **Terraform**, **Amazon EKS**, **Helm**, and **ArgoCD**. Git is the single source of truth: ArgoCD deploys the Helm charts in this repository and reverts manual changes in the cluster.

This repository focuses on **infrastructure and GitOps**. The application source code lives in a separate repository.

[Architecture](#architecture) · [Status](#current-status) · [Getting started](#getting-started--terraform) · [Deploying the app](#deploying-the-app-tm-project) · [Cost](#cost-awareness) · [Known limitations](#known-limitations) · [Roadmap](#roadmap)

## Project Goals

* Provision AWS infrastructure using Terraform
* Deploy and manage an Amazon EKS cluster
* Use GitOps with ArgoCD for continuous deployment
* Deploy applications with Helm
* Monitor the platform with Prometheus, Grafana, and Loki (planned, not built yet)
* Demonstrate production-oriented DevOps and Platform Engineering practices

## Architecture

How it works today:

```mermaid
flowchart LR
    dev["Application repo<br/>(separate)"] -- "docker build + push<br/>(by hand)" --> ecr[("Amazon ECR")]
    dev -- "edit image tag in<br/>helm/*/values.yaml" --> git["This repo<br/>Helm charts + ArgoCD apps"]
    git -- "watches main" --> argo["ArgoCD"]

    subgraph aws["AWS VPC (Terraform)"]
        subgraph eks["Amazon EKS, private subnets"]
            argo -- "sync + self-heal" --> apps["Frontend + Backend<br/>behind NGINX Ingress"]
        end
        apps --> rds[("RDS PostgreSQL<br/>private subnets")]
    end

    ecr -. "image pull" .-> apps
    user(["Browser"]) -- "HTTP via load balancer" --> apps
```

Planned: a GitHub Actions pipeline in the application repository that does the build, push and tag update steps. The CI in this repository only checks the Terraform and Helm files.

## Technology Stack

| Layer | Tools |
|---|---|
| Cloud | AWS |
| Infrastructure as Code | Terraform |
| Container orchestration | Amazon EKS |
| Container registry | Amazon ECR |
| Database | Amazon RDS PostgreSQL |
| Package manager | Helm |
| GitOps | ArgoCD |
| Ingress | NGINX Ingress Controller |
| Observability (planned) | Prometheus, Grafana, Loki |
| CI | GitHub Actions (Terraform fmt/validate, Helm lint/template) |

## Repository Structure

```
.
├── terraform/              # AWS infrastructure (Terraform)
│   ├── main.tf             # Root module — wires child modules together
│   ├── variables.tf        # Input variable declarations
│   ├── outputs.tf          # Values exposed via `terraform output`
│   ├── providers.tf        # AWS + Kubernetes provider configuration
│   ├── versions.tf         # Explicit provider version requirements
│   ├── ecr.tf               # ECR repositories for the app images
│   ├── app-secrets.tf       # App namespace + Secret (DB creds, JWT key)
│   ├── example.tfvars      # Example variable values (safe to commit)
│   └── modules/
│       ├── vpc/             # VPC, subnets, NAT gateway, IGW
│       ├── eks/              # EKS cluster + managed node group
│       └── rds/               # RDS PostgreSQL instance
├── helm/                   # Helm charts for applications
│   ├── backend/            # FastAPI backend chart
│   └── frontend/           # React/Vite frontend chart (+ Ingress)
├── argocd/apps/            # ArgoCD Application manifests (GitOps)
├── scripts/                # init-cluster.sh / destroy-cluster.sh
└── .github/workflows/      # CI: Terraform fmt/validate, Helm lint/template
```

## Current Status

| Phase | Component | Status |
|---|---|---|
| 1 | VPC (subnets, NAT, IGW) | Done |
| 2 | EKS cluster + node group | Done |
| 3 | NGINX Ingress + ArgoCD | Done |
| 4 | RDS PostgreSQL | Done |
| 5 | ECR repos + app namespace/Secret | Done |
| 6 | Application Helm charts (backend/frontend) | Done |
| 7 | CI checks in this repo (Terraform fmt/validate, Helm lint/template) | Done |
| 8 | Image build + push pipeline (GitHub Actions → ECR) | Planned |
| 9 | Monitoring stack | Planned |

## Prerequisites

Install the following tools locally:

| Tool | Purpose | Verify |
|---|---|---|
| [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) | Authenticate and interact with AWS | `aws --version` |
| [Terraform](https://developer.hashicorp.com/terraform/install) | Provision infrastructure | `terraform version` |
| [kubectl](https://kubernetes.io/docs/tasks/tools/) | Manage Kubernetes (needed for EKS phase) | `kubectl version --client` |
| [Helm](https://helm.sh/docs/intro/install/) | Package manager for Kubernetes (later phases) | `helm version` |

### AWS credentials

Configure credentials with access to your target region:

```bash
aws configure
aws sts get-caller-identity
```

Ensure your IAM policy allows the region you deploy into (`example.tfvars` uses **us-east-1**).

## Getting Started — Terraform

To bring up the whole platform in one go, run `./scripts/init-cluster.sh`. The steps below run only the Terraform part by hand.

`terraform apply` in this folder creates everything in it, not only the VPC: the VPC, the EKS cluster and nodes, the RDS database, the ECR repositories, the app namespace and its Secret. These cost money while they run (see [Cost Awareness](#cost-awareness)).

### 1. Configure variables

Variable values are **not** committed to git. Copy the example file and edit it:

```bash
cd terraform
cp example.tfvars terraform.tfvars
```

Key settings in `terraform.tfvars`:

| Variable | Description | Value in `example.tfvars` |
|---|---|---|
| `project_name` | Prefix for resource names and tags | `aws-eks-platform` |
| `aws_region` | AWS region | `us-east-1` |
| `vpc_cidr` | VPC CIDR block | `10.0.0.0/16` |
| `availability_zones` | AZs for subnet placement | `us-east-1a`, `us-east-1b` |
| `public_subnets` | Public subnet CIDRs (one per AZ) | `10.0.1.0/24`, `10.0.2.0/24` |
| `private_subnets` | Private subnet CIDRs (EKS nodes, RDS) | `10.0.10.0/24`, `10.0.20.0/24` |

These six have no default, so they must be set. Other settings have defaults in `variables.tf` and can be changed in `terraform.tfvars` too:

* `endpoint_public_access_cidrs` — who can reach the public EKS API endpoint. The default is `["0.0.0.0/0"]` (everyone). Set it to your own IP, for example `["203.0.113.10/32"]`.
* `single_nat_gateway` — `true` by default (one shared NAT Gateway).
* `db_multi_az`, `db_backup_retention_period`, `db_skip_final_snapshot`, `db_deletion_protection` — database safety settings. The defaults are lab settings (see [Known Limitations](#known-limitations)).

### 2. Initialize Terraform

Downloads providers and modules:

```bash
terraform init
```

### 3. Preview changes

```bash
terraform plan
```

### 4. Apply infrastructure

```bash
terraform apply
```

This creates the whole stack: the VPC (public/private subnets across two AZs, Internet Gateway, and a single NAT Gateway, cost-optimized for dev/lab), the EKS cluster and its node group, the RDS PostgreSQL instance, the ECR repositories, and the app namespace with the backend Secret.

### 5. Read outputs

Root `outputs.tf` re-exports values from the modules:

```bash
terraform output
terraform output vpc_id
terraform output private_subnet_ids
terraform output -json
```

### 6. Tear down (when finished experimenting)

```bash
terraform destroy
```

Run destroy when you are not actively using the environment — the NAT Gateway, the EKS cluster, the nodes and the RDS instance all incur hourly charges.

If ArgoCD and the apps are installed, use `./scripts/destroy-cluster.sh` instead: it deletes the ArgoCD apps (and the ingress load balancer) first, then runs `terraform destroy`. It asks you to type `destroy` before it starts (`--yes` skips the question).

## Terraform Layout

Understanding how configuration flows through the repo:

```
terraform.tfvars          →  actual values (local, gitignored)
       ↓
variables.tf              →  declares inputs (var.project_name, etc.)
       ↓
main.tf                   →  calls modules (creates infrastructure)
       ↓
modules/vpc/outputs.tf    →  module exposes vpc_id, subnet IDs, etc.
       ↓
outputs.tf                →  re-exports selected values for the CLI
```

**`main.tf`** defines *what to build*. **`outputs.tf`** defines *what to display* after apply.

## VPC Module Details

The VPC module wraps [`terraform-aws-modules/vpc/aws`](https://registry.terraform.io/modules/terraform-aws-modules/vpc/aws) and configures:

* **Public subnets** — resources that need direct internet access (load balancers)
* **Private subnets** — EKS worker nodes and RDS (outbound via NAT)
* **Single NAT Gateway** — one shared NAT for all private subnets (lower cost for dev; set `single_nat_gateway = false` in `terraform.tfvars` for HA in production)
* **EKS subnet tags** — `kubernetes.io/role/elb` and `kubernetes.io/role/internal-elb` so the AWS Load Balancer Controller can discover subnets later

## Verify with AWS CLI

After `terraform apply`, cross-check resources in AWS:

```bash
# VPC
aws ec2 describe-vpcs \
  --filters "Name=tag:Project,Values=aws-eks-platform" \
  --region us-east-1 \
  --output table

# Subnets
aws ec2 describe-subnets \
  --filters "Name=tag:Project,Values=aws-eks-platform" \
  --region us-east-1 \
  --query 'Subnets[*].[SubnetId,CidrBlock,AvailabilityZone,MapPublicIpOnLaunch]' \
  --output table

# NAT Gateways (billable while running)
aws ec2 describe-nat-gateways \
  --filter "Name=state,Values=available" \
  --region us-east-1 \
  --output table
```

## Responsibilities

This repository is responsible for:

* AWS infrastructure provisioning
* Kubernetes platform configuration
* GitOps configuration
* Application deployment configuration
* Monitoring and observability (planned)

This repository does **not** contain application source code.

## Deployment Flow

How it works today:

1. The Docker images are built from the application repository by hand.
2. The images are pushed to Amazon ECR by hand.
3. `image.tag` in `helm/backend/values.yaml` / `helm/frontend/values.yaml` is edited by hand, committed and pushed to this repository.
4. ArgoCD detects the change in Git.
5. ArgoCD deploys the new version to Amazon EKS.

Planned: steps 1–3 done by a GitHub Actions pipeline in the application repository.

## Deploying the App (TM-Project)

The `helm/backend` and `helm/frontend` charts deploy a Task Manager app
(FastAPI + Postgres + React/Vite, source in a separate local repo) into the
`tm-project` namespace. The Ingress in the frontend chart routes `/api` to
the backend Service and `/` to the frontend Service, so both are reached
through the **same** host — meaning the frontend must be built with an empty
API URL, not `localhost`.

**One-time setup**, after `terraform apply` has created the EKS cluster, ECR
repos, and the `tm-project-backend-secrets` Secret:

```bash
# 1. Get the ECR repository URLs
cd terraform
terraform output -json ecr_repository_urls
# {"tm-project-backend": "<account-id>.dkr.ecr.us-east-1.amazonaws.com/tm-project-backend", ...}

# 2. Log in to ECR
aws ecr get-login-password --region us-east-1 \
  | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com

# 3. Build + push the backend
cd <path-to>/TM-Project/backend
docker build -t <account-id>.dkr.ecr.us-east-1.amazonaws.com/tm-project-backend:0.1.0 .
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/tm-project-backend:0.1.0

# 4. Build + push the frontend — note the build arg: since the Ingress
#    serves both frontend and backend from the same host, the API URL must
#    be empty (the app already adds /api to every call), not localhost.
#    Needs the app commit that reads VITE_API_URL with `??` instead of `||`.
cd ../frontend
docker build --build-arg VITE_API_URL= \
  -t <account-id>.dkr.ecr.us-east-1.amazonaws.com/tm-project-frontend:0.1.0 .
docker push <account-id>.dkr.ecr.us-east-1.amazonaws.com/tm-project-frontend:0.1.0
```

Then update `image.repository` and `image.tag` in `helm/backend/values.yaml` and
`helm/frontend/values.yaml` to the URL and version above, commit and push (ArgoCD reads
these charts straight from this git repo), and apply the Applications:

```bash
kubectl apply -f argocd/apps/backend.yaml -f argocd/apps/frontend.yaml
```

(`scripts/init-cluster.sh` already applies everything in `argocd/apps/`, so
this step is only needed if you add these apps after the initial run.)

Find the app's public URL via the ingress-nginx load balancer:

```bash
kubectl get svc -n ingress-nginx ingress-nginx-controller
# open http://<EXTERNAL-IP-hostname>/
```

To ship a new version later: rebuild + push a new image tag, bump
`image.tag` in the relevant `values.yaml`, commit — ArgoCD's automated sync
picks it up (self-heal is on, so manual `kubectl edit` changes get reverted).

## Cost Awareness

Resources that incur ongoing charges even when idle:

| Resource | Approximate cost |
|---|---|
| NAT Gateway | ~$32+/month per gateway + data transfer |
| EKS control plane | ~$73/month |
| EC2 worker nodes | `t3.medium` × 2 ≈ $60/month (or ~$0.08/hr while running) |
| RDS PostgreSQL | `db.t4g.micro` ≈ $12/month (or ~$0.016/hr while running) |
| ECR storage | Negligible for a few images; lifecycle policy keeps only the last 10 |

Not included in the table: the load balancer created by ingress-nginx and the public IPv4 address charges.

Use `./scripts/destroy-cluster.sh` (or `terraform destroy`) to remove the whole stack when not in use — this is the main lever for cost control while learning. Set an [AWS Budget](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-create.html) alert on your account.

## Git and Secrets

The following are **gitignored** and must stay local:

* `terraform.tfvars` — your environment-specific values
* `*.tfstate` — Terraform state (contains resource IDs and metadata, and also the database password and the app secret key in plain text)
* `.terraform/` — downloaded providers and modules

**Committed** to git:

* `terraform/example.tfvars` — template for teammates
* `terraform/.terraform.lock.hcl` — pins provider versions

## Known Limitations

What is not production-ready today:

* Terraform state is local and holds the database password and the app secret key in plain text. Planned: remote encrypted state.
* The app is served over plain HTTP, with no TLS, and CORS is open (`CORS_ORIGINS = "*"`).
* The app connects to the database with the RDS master user.
* The public EKS API endpoint is open to every IP by default. Set `endpoint_public_access_cidrs` to your own IP `/32`.
* The database uses lab settings by default: no final snapshot on destroy, no deletion protection, 1 day of backups, single AZ.
* Not every version is pinned: the ArgoCD chart is installed without `--version`, ingress-nginx uses `4.*`, and the EKS add-ons use `most_recent`.
* Images must be built and pushed to ECR by hand before the apps become healthy.
* The image registry in `helm/backend/values.yaml` and `helm/frontend/values.yaml` points at the author's AWS account. Anyone else must change it.
* The community ingress-nginx controller was [retired by the Kubernetes project](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/) (announced 11 Nov 2025, best-effort maintenance until March 2026). Planned: move to Gateway API or another maintained controller.

## Roadmap

Done:

* **EKS** — cluster, managed node group, OIDC provider
* **Ingress + GitOps** — NGINX Ingress Controller, ArgoCD bootstrap
* **Applications** — Helm charts, ArgoCD Applications
* **Data** — RDS PostgreSQL in private subnets
* **CI checks** — Terraform fmt/validate and Helm lint/template in this repo

Planned:

1. **CI/CD** — GitHub Actions pipeline in the application repo (build, push to ECR, update the image tag)
2. **Observability** — kube-prometheus-stack, Loki, Grafana dashboards
3. **Remote state** — S3 backend with encryption and state locking
4. **Ingress** — replace ingress-nginx with Gateway API or another maintained controller
5. **IRSA** — IAM roles for service accounts (the OIDC provider already exists, no role uses it yet)
