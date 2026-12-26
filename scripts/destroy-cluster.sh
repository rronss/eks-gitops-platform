#!/usr/bin/env bash
#
# Tears down everything created by scripts/init-cluster.sh: the ArgoCD apps
# (incl. the ingress load balancer), ArgoCD itself and the full Terraform stack (VPC + EKS + RDS + ECR
# repos + app namespace/Secret).
#
# Run this when you're done for the day to avoid paying for the EKS control
# plane, worker nodes, NAT gateway, and RDS instance overnight.
#
# Usage:
#   ./scripts/destroy-cluster.sh          # asks you to type "destroy" first
#   ./scripts/destroy-cluster.sh --yes    # skips the question

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
TERRAFORM_DIR="$REPO_ROOT/terraform"

ASSUME_YES=false
case "${1:-}" in
  "") ;;
  --yes) ASSUME_YES=true ;;
  *)
    echo "Usage: $0 [--yes]" >&2
    exit 1
    ;;
esac

log() { printf '\n\033[1;34m==>\033[0m %s\n' "$1"; }
warn() { printf '\n\033[1;33mWARNING:\033[0m %s\n' "$1" >&2; }

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

for cmd in terraform aws kubectl helm; do
  require_cmd "$cmd"
done

# Prints one Terraform output, or nothing when the state does not have it.
# With an empty state Terraform prints a warning box instead of a value, so
# anything that is not a plain name (letters, digits, - and _) is dropped.
tf_output() {
  local value
  value="$(terraform -chdir="$TERRAFORM_DIR" output -raw "$1" 2>/dev/null)" || return 0
  case "$value" in
    *[!A-Za-z0-9_-]*) return 0 ;;
  esac
  printf '%s' "$value"
}

# The cluster name and region come from the Terraform state, so kubectl and
# helm below can only act on the cluster this repo created, not on whatever
# cluster kubectl happens to point at.
CLUSTER_NAME="$(tf_output cluster_name)"
# The AWS_REGION env var is only a fallback, for a state that was written
# before the aws_region output existed.
STATE_REGION="$(tf_output aws_region)"
AWS_REGION="${STATE_REGION:-${AWS_REGION:-}}"

if [ "$ASSUME_YES" != true ]; then
  echo "This destroys the whole stack: VPC, EKS cluster, RDS database, ECR repos and their images."
  echo "  Terraform dir: $TERRAFORM_DIR"
  echo "  Cluster:       ${CLUSTER_NAME:-not found in the Terraform state}"
  echo "  Region:        ${AWS_REGION:-unknown}"
  answer=""
  read -r -p 'Type "destroy" to continue: ' answer || true
  if [ "$answer" != "destroy" ]; then
    echo "Aborted, nothing was deleted."
    exit 1
  fi
fi

# Set to true when the Kubernetes cleanup does not finish. Used at the end to
# explain a failed terraform destroy.
CLEANUP_FAILED=false

if [ -z "$CLUSTER_NAME" ]; then
  log "No cluster name in the Terraform state, skipping the Kubernetes cleanup"
else
  if [ -z "$AWS_REGION" ]; then
    echo "Cannot tell which region $CLUSTER_NAME is in. Set AWS_REGION and run again." >&2
    exit 1
  fi

  log "Pointing kubectl at $CLUSTER_NAME ($AWS_REGION)"
  if aws eks update-kubeconfig --name "$CLUSTER_NAME" --region "$AWS_REGION"; then
    log "Deleting ArgoCD apps (this removes the ingress load balancer) and waiting for it to be gone"
    if ! kubectl delete -f "$REPO_ROOT/argocd/apps/" --ignore-not-found --wait --timeout=300s; then
      CLEANUP_FAILED=true
      warn "The ArgoCD apps were not deleted cleanly. The ingress load balancer may still exist, and then terraform destroy can fail on the VPC."
    fi
    if ! kubectl wait --for=delete svc/ingress-nginx-controller -n ingress-nginx --timeout=300s; then
      CLEANUP_FAILED=true
      warn "The ingress-nginx Service is still there. Its load balancer may still exist, and then terraform destroy can fail on the VPC."
    fi

    log "Uninstalling ArgoCD (best-effort, ignored if already gone)"
    helm uninstall argocd -n argocd ||
      echo "ArgoCD was not uninstalled (it may already be gone). Continuing: terraform destroy removes the cluster anyway."
  else
    # Do not run kubectl here: it would act on whatever cluster is current.
    CLEANUP_FAILED=true
    warn "Could not connect kubectl to $CLUSTER_NAME, so the Kubernetes cleanup was skipped. If the ingress load balancer still exists, terraform destroy can fail on the VPC."
  fi
fi

log "Terraform destroy (VPC + EKS + RDS + ECR + app namespace/Secret)"
if ! terraform -chdir="$TERRAFORM_DIR" destroy -auto-approve; then
  echo "terraform destroy failed." >&2
  if [ "$CLEANUP_FAILED" = true ]; then
    echo "The Kubernetes cleanup above did not finish, so a load balancer may still be using the VPC." >&2
    echo "Look in the AWS console (EC2 > Load Balancers), delete it, then run this script again." >&2
  fi
  exit 1
fi

REGION_HINT="${AWS_REGION:-<region>}"

log "Done. Verify nothing billable is left running:"
cat <<EOF
  aws eks list-clusters --region $REGION_HINT
  aws ec2 describe-nat-gateways --filter "Name=state,Values=available" --region $REGION_HINT
  aws ec2 describe-instances --filters "Name=instance-state-name,Values=running" --region $REGION_HINT
EOF
