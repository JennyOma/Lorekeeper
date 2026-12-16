
# LoreKeeper local development environment
# Retrieves existing AWS resource details.
# No passwords, tokens or credentials are stored here.

$ErrorActionPreference = "Stop"

$region = "eu-west-2"
$profile = "default"

Write-Host "Loading LoreKeeper AWS configuration..."

# Find the Cognito user pool.
$poolId = aws cognito-idp list-user-pools `
    --max-results 60 `
    --region $region `
    --profile $profile `
    --query "UserPools[?Name=='lorekeeper-dev-users'].Id | [0]" `
    --output text

if ($LASTEXITCODE -ne 0 -or
    [string]::IsNullOrWhiteSpace($poolId) -or
    $poolId -eq "None") {
    throw "Could not find the Cognito user pool. Check your AWS login."
}

# Find the Cognito app client.
$clientId = aws cognito-idp list-user-pool-clients `
    --user-pool-id $poolId `
    --max-results 60 `
    --region $region `
    --profile $profile `
    --query "UserPoolClients[?ClientName=='lorekeeper-dev-client'].ClientId | [0]" `
    --output text

if ($LASTEXITCODE -ne 0 -or
    [string]::IsNullOrWhiteSpace($clientId) -or
    $clientId -eq "None") {
    throw "Could not find the LoreKeeper Cognito app client."
}

# Find the Cognito hosted-login domain prefix.
$domain = aws cognito-idp describe-user-pool `
    --user-pool-id $poolId `
    --region $region `
    --profile $profile `
    --query "UserPool.Domain" `
    --output text

if ($LASTEXITCODE -ne 0 -or
    [string]::IsNullOrWhiteSpace($domain) -or
    $domain -eq "None") {
    throw "Could not find the Cognito login domain."
}

# Find the HTTP API endpoint.
$apiUrl = aws apigatewayv2 get-apis `
    --region $region `
    --profile $profile `
    --query "Items[?Name=='lorekeeper-dev-api'].ApiEndpoint | [0]" `
    --output text

if ($LASTEXITCODE -ne 0 -or
    [string]::IsNullOrWhiteSpace($apiUrl) -or
    $apiUrl -eq "None") {
    throw "Could not find the LoreKeeper API endpoint."
}

# Set environment variables for this terminal session.
$env:LOREKEEPER_CLIENT_ID = $clientId
$env:LOREKEEPER_AUTH_URL = "https://${domain}.auth.${region}.amazoncognito.com"
$env:LOREKEEPER_API_URL = $apiUrl

Write-Host ""
Write-Host "LoreKeeper environment loaded successfully!" -ForegroundColor Green
Write-Host "Region: $region"
Write-Host "Cognito client: configured"
Write-Host "Cognito login URL: configured"
Write-Host "API endpoint: configured"
