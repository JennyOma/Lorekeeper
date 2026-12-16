
# LoreKeeper - Secure upload API route

# 1. Connect API Gateway to our Lambda function
resource "aws_apigatewayv2_integration" "upload" {
  api_id = aws_apigatewayv2_api.lorekeeper.id

  integration_type       = "AWS_PROXY"
  integration_uri        = aws_lambda_function.upload.invoke_arn
  payload_format_version = "2.0"
}

# 2. Create the authenticated upload route
resource "aws_apigatewayv2_route" "upload" {
  api_id = aws_apigatewayv2_api.lorekeeper.id

  route_key            = "POST /uploads"
  authorization_type   = "JWT"
  authorizer_id        = aws_apigatewayv2_authorizer.cognito.id
  authorization_scopes = ["${aws_cognito_resource_server.lorekeeper.identifier}/uploads.write"]

  target = "integrations/${aws_apigatewayv2_integration.upload.id}"
}

# 3. Allow this API route to invoke Lambda
resource "aws_lambda_permission" "upload_from_api" {
  statement_id  = "AllowLorekeeperUploadFromAPI"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.upload.function_name
  principal     = "apigateway.amazonaws.com"

  source_arn = "${aws_apigatewayv2_api.lorekeeper.execution_arn}/*/POST/uploads"
}

# 4. Deploy the HTTP API automatically
resource "aws_apigatewayv2_stage" "default" {
  api_id = aws_apigatewayv2_api.lorekeeper.id

  name        = "$default"
  auto_deploy = true

  default_route_settings {
    throttling_rate_limit  = 2
    throttling_burst_limit = 5
  }
}
