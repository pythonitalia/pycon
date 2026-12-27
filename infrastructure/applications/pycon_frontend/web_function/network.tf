resource "aws_security_group" "network_connector" {
  name        = "${local.name}-network-connector"
  description = "${local.name} web function outbound traffic"
  vpc_id      = var.vpc_id

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${local.name}-network-connector"
  }
}

resource "aws_security_group_rule" "server_redis" {
  type                     = "ingress"
  from_port                = 6379
  to_port                  = 6379
  protocol                 = "tcp"
  source_security_group_id = aws_security_group.network_connector.id
  security_group_id        = var.server_security_group_id
}

resource "aws_iam_role" "network_connector" {
  name = "${local.name}-network-connector"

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

resource "aws_iam_role_policy" "network_connector" {
  name = "network-interfaces"
  role = aws_iam_role.network_connector.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid    = "CreateENI"
        Effect = "Allow"
        Action = "ec2:CreateNetworkInterface"
        Resource = [
          "arn:aws:ec2:*:*:network-interface/*",
          "arn:aws:ec2:*:*:subnet/*",
          "arn:aws:ec2:*:*:security-group/*",
        ]
      },
      {
        Sid      = "TagENI"
        Effect   = "Allow"
        Action   = "ec2:CreateTags"
        Resource = "arn:aws:ec2:*:*:network-interface/*"
        Condition = {
          StringEquals = {
            "ec2:ManagedResourceOperator" = "network-connectors.lambda.amazonaws.com"
          }
        }
      },
      {
        Sid      = "AllocateEIP"
        Effect   = "Allow"
        Action   = "ec2:AllocateAddress"
        Resource = "arn:aws:ec2:*:*:elastic-ip/*"
      },
      {
        Sid      = "AssociateConnectorEIP"
        Effect   = "Allow"
        Action   = "ec2:AssociateAddress"
        Resource = "arn:aws:ec2:*:*:elastic-ip/*"
        Condition = {
          StringLike = {
            "aws:ResourceTag/aws:lambda:networkConnectorId" = "nc-*"
          }
        }
      },
      {
        Sid      = "ManageEIPOnConnectorENI"
        Effect   = "Allow"
        Action   = ["ec2:AllocateAddress", "ec2:AssociateAddress"]
        Resource = "arn:aws:ec2:*:*:network-interface/*"
        Condition = {
          StringEquals = {
            "ec2:ManagedResourceOperator" = "network-connectors.lambda.amazonaws.com"
          }
        }
      },
    ]
  })
}

# aws_lambdacore_network_connector cannot request service-managed Elastic IPs,
# and without them a connector in a public subnet has no route to the internet.
resource "aws_cloudcontrolapi_resource" "network_connector" {
  type_name = "AWS::Lambda::NetworkConnector"

  desired_state = jsonencode({
    Name         = local.name
    OperatorRole = aws_iam_role.network_connector.arn
    Configuration = {
      VpcEgressConfiguration = {
        SubnetIds                      = var.subnet_ids
        SecurityGroupIds               = [aws_security_group.network_connector.id]
        NetworkProtocol                = "IPv4"
        AssociatedComputeResourceTypes = ["WebFunction"]
        ElasticIpConfiguration = {
          Type = "ServiceManaged"
        }
      }
    }
  })

  depends_on = [aws_iam_role_policy.network_connector]
}

locals {
  network_connector = jsondecode(aws_cloudcontrolapi_resource.network_connector.properties)
}
