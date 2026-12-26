# Copy to terraform.tfvars and adjust for your environment:
#   cp example.tfvars terraform.tfvars

project_name = "aws-eks-platform"

aws_region = "us-east-1"

vpc_cidr = "10.0.0.0/16"

availability_zones = [
  "us-east-1a",
  "us-east-1b"
]

public_subnets = [
  "10.0.1.0/24",
  "10.0.2.0/24"
]

private_subnets = [
  "10.0.10.0/24",
  "10.0.20.0/24"
]

# Optional settings. Uncomment a line to change it; the defaults are in variables.tf.

# Who can reach the public EKS API endpoint. The default is open to everyone.
# Set it to your own public IP (find it with: curl https://checkip.amazonaws.com).
# endpoint_public_access_cidrs = ["203.0.113.10/32"]

# false = one NAT Gateway per availability zone (HA, costs more).
# single_nat_gateway = true

# Database safety settings (lab defaults: cheap and easy to destroy).
# db_multi_az                = false
# db_backup_retention_period = 1
# db_skip_final_snapshot     = true
# db_deletion_protection     = false
