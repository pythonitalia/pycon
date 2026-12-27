module "web_function" {
  source = "./web_function"
  count  = var.web_function_enabled ? 1 : 0

  code_bucket_name         = var.web_function_code_bucket_name
  githash                  = data.external.githash.result.githash
  vpc_id                   = var.vpc_id
  subnet_ids               = var.public_subnets_ids
  server_security_group_id = var.server_security_group_id
  domain                   = "${terraform.workspace}-frontend-lambda.pycon.it"
  zone_id                  = data.aws_route53_zone.zone.zone_id
  certificate_arn          = var.certificate_arn

  environment_variables = {
    CMS_HOSTNAME      = module.secrets.value.cms_hostname
    CONFERENCE_CODE   = module.secrets.value.conference_code
    REVALIDATE_SECRET = module.secrets.value.revalidate_secret
    CMS_ADMIN_HOST    = local.admin_host
    API_URL_SERVER    = "http://${var.server_ip}"
    # Not the ECS task's database: the two builds of a commit emit different
    # asset hashes, so a page cached by one is broken when served by the other.
    REDIS_URL  = "redis://${var.server_ip}/4"
    GIT_HASH   = data.external.githash.result.githash
    SENTRY_DSN = module.secrets.value.sentry_dsn
  }
}
