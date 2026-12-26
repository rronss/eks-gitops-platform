variable "project_name" {
  type = string
}

variable "aws_region" {
  type = string
}

variable "vpc_cidr" {
  type = string
}

variable "availability_zones" {
  type = list(string)
}

variable "public_subnets" {
  type = list(string)
}

variable "private_subnets" {
  type = list(string)
}

variable "single_nat_gateway" {
  description = "One shared NAT Gateway (cheaper) instead of one per availability zone (HA)"
  type        = bool
  default     = true
}

variable "kubernetes_version" {
  type    = string
  default = "1.35"
}

variable "endpoint_public_access_cidrs" {
  description = "CIDR blocks allowed to reach the public EKS API endpoint. Set to your own IP, e.g. [\"203.0.113.10/32\"]"
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "node_instance_types" {
  type    = list(string)
  default = ["t3.medium"]
}

variable "node_min_size" {
  type    = number
  default = 1
}

variable "node_max_size" {
  type    = number
  default = 3
}

variable "node_desired_size" {
  type    = number
  default = 2
}

variable "db_name" {
  type    = string
  default = "appdb"
}

variable "db_username" {
  type    = string
  default = "appuser"
}

variable "db_port" {
  type    = number
  default = 5432
}

variable "db_instance_class" {
  type    = string
  default = "db.t4g.micro"
}

variable "db_allocated_storage" {
  type    = number
  default = 20
}

# The four defaults below are lab settings: cheap and easy to destroy.
# Change them in terraform.tfvars for a database you want to keep.
variable "db_multi_az" {
  description = "Run a standby replica in a second AZ (extra cost)"
  type        = bool
  default     = false
}

variable "db_backup_retention_period" {
  description = "Number of days to keep automated backups"
  type        = number
  default     = 1
}

variable "db_skip_final_snapshot" {
  description = "Skip the final snapshot on destroy. When false, destroy takes a snapshot named <project_name>-db-final first"
  type        = bool
  default     = true
}

variable "db_deletion_protection" {
  description = "Block deletion of the database until this is set back to false"
  type        = bool
  default     = false
}

variable "app_namespace" {
  description = "Kubernetes namespace the app (backend/frontend Helm charts) will be deployed into"
  type        = string
  default     = "tm-project"
}

variable "ecr_repositories" {
  description = "Names of the ECR repositories to create for the app images"
  type        = list(string)
  default     = ["tm-project-backend", "tm-project-frontend"]
}