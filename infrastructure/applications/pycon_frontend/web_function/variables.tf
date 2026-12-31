variable "code_bucket_name" {}
variable "githash" {}
variable "environment_variables" {
  type = map(string)
}
variable "vpc_id" {}
variable "subnet_ids" {
  type = list(string)
}
variable "server_security_group_id" {}
variable "domain" {}
variable "zone_id" {}
variable "certificate_arn" {}
