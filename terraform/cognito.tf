
# LoreKeeper - User authentication

resource "aws_cognito_user_pool" "users" {
  name           = "lorekeeper-dev-users"
  user_pool_tier = "LITE"

  # Users will sign in using email addresses
  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]

  # Do not allow public self-registration
  admin_create_user_config {
    allow_admin_create_user_only = true
  }

  password_policy {
    minimum_length    = 12
    require_lowercase = true
    require_uppercase = true
    require_numbers   = true
    require_symbols   = true
  }
}

# Application client for future sign-in
resource "aws_cognito_user_pool_client" "web" {
  name         = "lorekeeper-dev-client"
  user_pool_id = aws_cognito_user_pool.users.id

  # Browser applications cannot safely store client secrets
  generate_secret               = false
  prevent_user_existence_errors = "ENABLED"

  explicit_auth_flows = [
    "ALLOW_USER_SRP_AUTH",
    "ALLOW_REFRESH_TOKEN_AUTH"
  ]

  access_token_validity  = 15
  id_token_validity      = 15
  refresh_token_validity = 1

  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "days"
  }

  # Allow browser-based sign-in
  allowed_oauth_flows_user_pool_client = true
  allowed_oauth_flows                  = ["code"]
  allowed_oauth_scopes = [
    "openid",
    "email",
    "${aws_cognito_resource_server.lorekeeper.identifier}/uploads.write"
  ]

  # Return users to our future local application
  callback_urls = ["http://localhost:3000/callback"]
  logout_urls   = ["http://localhost:3000/"]

  supported_identity_providers = ["COGNITO"]

} # This closes the web client resource

# LoreKeeper - Cognito hosted sign-in domain

resource "aws_cognito_user_pool_domain" "login" {
  domain = "lorekeeper-dev-${replace(lower(aws_cognito_user_pool.users.id), "_", "-")}"

  user_pool_id          = aws_cognito_user_pool.users.id
  managed_login_version = 1
}

# LoreKeeper - Custom API permissions

resource "aws_cognito_resource_server" "lorekeeper" {
  identifier   = "lorekeeper"
  name         = "LoreKeeper API"
  user_pool_id = aws_cognito_user_pool.users.id

  scope {
    scope_name        = "uploads.write"
    scope_description = "Request document upload permission"
  }
}
