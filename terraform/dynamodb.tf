
# LoreKeeper - DynamoDB document metadata

resource "aws_dynamodb_table" "documents" {
  name         = "lorekeeper-dev-documents"
  billing_mode = "PAY_PER_REQUEST"

  # Composite primary key
  hash_key  = "UserID"
  range_key = "DocumentID"

  attribute {
    name = "UserID"
    type = "S"
  }

  attribute {
    name = "DocumentID"
    type = "S"
  }

  # Use the AWS-managed DynamoDB KMS key
  server_side_encryption {
    enabled = true
  }

  tags = {
    Project     = "LoreKeeper"
    Environment = "dev"
  }
}
