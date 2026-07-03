# INTENTIONALLY VULNERABLE - for IaCGuard demo purposes only. Do not deploy.

resource "aws_db_instance" "orders_db" {
  identifier             = "orders-db-demo"
  engine                 = "postgres"
  instance_class         = "db.t3.micro"
  allocated_storage      = 20
  publicly_accessible    = true
  storage_encrypted      = false
  backup_retention_period = 0
  deletion_protection    = false
  username               = "dbadmin"
  password               = "SuperSecret123!"
}
