data "aws_ami" "amazon_linux" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-2023*-x86_64"]
  }

  filter {
    name   = "state"
    values = ["available"]
  }
}

data "aws_subnet" "env" {
  id = var.subnet_id
}

resource "aws_security_group" "env_sg" {
  name        = "${local.name_prefix}-sg"
  description = "No inbound rules; outbound TLS only."
  vpc_id      = data.aws_subnet.env.vpc_id

  egress {
    description = "TLS egress; routes or VPC endpoints remain operator owned"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = local.common_tags
}

resource "aws_instance" "env" {
  ami                         = data.aws_ami.amazon_linux.id
  instance_type               = var.instance_type
  subnet_id                   = data.aws_subnet.env.id
  associate_public_ip_address = false
  vpc_security_group_ids      = [aws_security_group.env_sg.id]
  iam_instance_profile        = aws_iam_instance_profile.env.name

  metadata_options {
    http_tokens = "required"
  }

  root_block_device {
    encrypted   = true
    volume_type = "gp3"
    tags        = local.common_tags
  }

  tags = merge(local.common_tags, { Name = "${local.name_prefix}-instance" })

  lifecycle {
    ignore_changes = [ami]
  }
}
