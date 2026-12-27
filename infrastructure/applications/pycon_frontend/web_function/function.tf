locals {
  name = "pythonit-${terraform.workspace}-pycon-frontend"
}

resource "aws_lambdaweb_function" "frontend" {
  function_name = local.name
}

data "aws_s3_object" "code" {
  bucket = var.code_bucket_name
  key    = "${var.githash}.zip"
}

resource "aws_s3_bucket_policy" "code" {
  bucket = var.code_bucket_name

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AllowLambdaWebFunctionCodeAccess"
        Effect    = "Allow"
        Principal = { Service = "lambda.amazonaws.com" }
        Action    = ["s3:GetObject", "s3:GetObjectVersion"]
        Resource  = "arn:aws:s3:::${var.code_bucket_name}/*"
        Condition = {
          ArnLike = {
            "aws:SourceArn" = "${aws_lambdaweb_function.frontend.arn}/revision/*"
          }
        }
      }
    ]
  })
}

resource "aws_lambdaweb_function_revision" "frontend" {
  function_name = aws_lambdaweb_function.frontend.function_name

  build_config {
    runtime_config {
      runtime = "nodejs26.x"
    }

    code_config {
      s3_object {
        bucket     = data.aws_s3_object.code.bucket
        key        = data.aws_s3_object.code.key
        version_id = data.aws_s3_object.code.version_id
      }
    }
  }

  service_config {
    execution_role_arn           = aws_iam_role.execution.arn
    egress_network_connector_arn = local.network_connector.LatestVersionArn
    environment_variables        = var.environment_variables
  }

  # A revision that still receives traffic cannot be deleted: the replacement
  # is created first, the endpoint moves to it, and only then the old one goes.
  lifecycle {
    create_before_destroy = true
  }

  depends_on = [
    aws_s3_bucket_policy.code,
    aws_iam_role_policy.execution,
    aws_cloudwatch_log_group.logs,
    aws_cloudwatch_log_group.local_logs,
  ]
}

resource "aws_lambdaweb_function_endpoint" "frontend" {
  function_name        = aws_lambdaweb_function.frontend.function_name
  endpoint_name        = "cloudfront"
  endpoint_type        = "HomeRegion"
  auth_type            = "IamAuth"
  auto_deployment_mode = "Disabled"

  revision_weight {
    revision_id = aws_lambdaweb_function_revision.frontend.revision_id
    weight      = 100
  }

  scaling_config {
    max_environments = 4
  }
}

resource "aws_iam_role" "execution" {
  name = "${local.name}-web-function"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "lambda.amazonaws.com" }
        Action    = "sts:AssumeRole"
      }
    ]
  })
}

resource "aws_iam_role_policy" "execution" {
  name = "logs"
  role = aws_iam_role.execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = ["logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = [
          "${aws_cloudwatch_log_group.logs.arn}:*",
          "${aws_cloudwatch_log_group.local_logs.arn}:*",
        ]
      }
    ]
  })
}

# Lambda writes every event to the .local group and then copies it to the main one.
# Both are created here because groups Lambda creates on first use never expire their events.
resource "aws_cloudwatch_log_group" "logs" {
  name              = "/aws/lambda/web/${local.name}"
  retention_in_days = 3
}

resource "aws_cloudwatch_log_group" "local_logs" {
  name              = "/aws/lambda/web/${local.name}.local"
  retention_in_days = 3
}
