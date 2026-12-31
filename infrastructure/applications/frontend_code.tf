locals {
  frontend_web_function_enabled = !local.is_prod
}

# module.pycon_frontend is applied only once the frontend build has uploaded
# its package here, so that module cannot be the one creating the bucket.
resource "aws_s3_bucket" "frontend_code" {
  count  = local.frontend_web_function_enabled ? 1 : 0
  bucket = "pythonit-${terraform.workspace}-pycon-frontend-code"
}

# A Lambda Web Function revision can only load its code from a versioned bucket.
resource "aws_s3_bucket_versioning" "frontend_code" {
  count  = local.frontend_web_function_enabled ? 1 : 0
  bucket = aws_s3_bucket.frontend_code[0].id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "frontend_code" {
  count  = local.frontend_web_function_enabled ? 1 : 0
  bucket = aws_s3_bucket.frontend_code[0].id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
