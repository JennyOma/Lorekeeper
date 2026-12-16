
# LoreKeeper - Register completed S3 uploads in DynamoDB

# 1. Package our existing Python registration function
data "archive_file" "register_upload" {
  type        = "zip"
  source_file = "${path.module}/../backend/register_upload/handler.py"
  output_path = "${path.module}/register_upload.zip"
}

# 2. Create an execution role for the registration Lambda
resource "aws_iam_role" "register_upload" {
  name = "lorekeeper-dev-register-upload-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = "sts:AssumeRole"
      Principal = {
        Service = "lambda.amazonaws.com"
      }
    }]
  })
}

# 3. Allow writes only to LoreKeeper's documents table

resource "aws_iam_role_policy" "register_upload" {
  name = "lorekeeper-dev-register-upload-policy"
  role = aws_iam_role.register_upload.id

  policy = jsonencode({
    Version = "2012-10-17"

    Statement = [
      {
        Sid    = "ManageDocumentMetadata"
        Effect = "Allow"
        Action = [
          "dynamodb:PutItem",
          "dynamodb:UpdateItem"
        ]
        Resource = aws_dynamodb_table.documents.arn
      },
      {
        Sid    = "ReadUploadedDocuments"
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:GetObjectVersion"
        ]
        Resource = "${aws_s3_bucket.documents.arn}/uploads/*"
      },
      {
        Sid      = "DecryptDocumentUsingS3"
        Effect   = "Allow"
        Action   = ["kms:Decrypt"]
        Resource = aws_kms_key.documents.arn

        Condition = {
          StringEquals = {
            "kms:ViaService" = "s3.eu-west-2.amazonaws.com"
          }
        }
      }
    ]
  })
}

# 4. Allow technical CloudWatch logging
resource "aws_iam_role_policy_attachment" "register_upload_logs" {
  role       = aws_iam_role.register_upload.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

# 5. Set log retention to seven days
resource "aws_cloudwatch_log_group" "register_upload" {
  name              = "/aws/lambda/lorekeeper-dev-register-upload"
  retention_in_days = 7
}

# 6. Deploy the registration Lambda function
resource "aws_lambda_function" "register_upload" {
  function_name = "lorekeeper-dev-register-upload"
  description   = "Registers completed S3 document uploads"

  filename         = data.archive_file.register_upload.output_path
  source_code_hash = data.archive_file.register_upload.output_base64sha256

  role    = aws_iam_role.register_upload.arn
  handler = "handler.lambda_handler"
  runtime = "python3.12"

  memory_size = 128
  timeout     = 10

  environment {
    variables = {
      DOCUMENTS_TABLE      = aws_dynamodb_table.documents.name
      DOCUMENT_BUCKET      = aws_s3_bucket.documents.bucket
      DOCUMENT_KMS_KEY_ARN = aws_kms_key.documents.arn
    }
  }

  depends_on = [
    aws_iam_role_policy.register_upload,
    aws_iam_role_policy_attachment.register_upload_logs,
    aws_cloudwatch_log_group.register_upload
  ]
}

# 7. Permit our S3 bucket to invoke the Lambda
resource "aws_lambda_permission" "register_upload_from_s3" {
  statement_id  = "AllowLorekeeperS3UploadEvents"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.register_upload.function_name
  principal     = "s3.amazonaws.com"

  source_arn = aws_s3_bucket.documents.arn
}

# 8. Send new PDF uploads to the registration Lambda
resource "aws_s3_bucket_notification" "document_uploads" {
  bucket = aws_s3_bucket.documents.id

  lambda_function {
    lambda_function_arn = aws_lambda_function.register_upload.arn
    events              = ["s3:ObjectCreated:*"]

    filter_prefix = "uploads/"
    filter_suffix = ".pdf"
  }

  depends_on = [
    aws_lambda_permission.register_upload_from_s3
  ]
}
