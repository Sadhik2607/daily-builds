# Hardened reference configuration - should produce zero IaCGuard findings.

resource "aws_security_group" "web_sg_hardened" {
  name        = "web-sg-hardened"
  description = "Restricted demo security group"

  ingress {
    description = "https from corporate VPN only"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/16"]
  }

  ingress {
    description = "ssh from bastion subnet only"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["10.0.1.0/24"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["10.0.0.0/16"]
  }

  tags = {
    Environment = "production"
    Owner       = "platform-team"
    Project     = "iacguard-demo"
  }
}
