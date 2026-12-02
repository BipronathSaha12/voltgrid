# VoltGrid - Stripe Local Webhook Listener Helper
# Reads STRIPE_SECRET_KEY from backend/.env and forwards Stripe sandbox events
# to the local Django webhook endpoint without requiring admin privileges.

$ErrorActionPreference = "Stop"

$BackendDir = Split-Path -Parent $PSScriptRoot
$EnvFile = Join-Path $BackendDir ".env"
$StripeExe = Join-Path $BackendDir "venv\Scripts\stripe.exe"

if (-not (Test-Path $StripeExe)) {
    Write-Error "Stripe CLI not found at $StripeExe. Install Stripe CLI into backend/venv/Scripts/stripe.exe first."
}

if (Test-Path $EnvFile) {
    Get-Content $EnvFile | ForEach-Object {
        if ($_ -match '^\s*STRIPE_SECRET_KEY\s*=\s*(.+?)\s*$') {
            $env:STRIPE_API_KEY = $Matches[1]
        }
    }
}

if (-not $env:STRIPE_API_KEY) {
    Write-Error "STRIPE_SECRET_KEY not set in backend/.env."
}

Write-Host "Starting Stripe webhook forwarder to http://127.0.0.1:8000/api/orders/webhook/stripe/ ..."
& $StripeExe listen `
    --events checkout.session.completed,checkout.session.expired,checkout.session.async_payment_failed,payment_intent.payment_failed `
    --forward-to http://127.0.0.1:8000/api/orders/webhook/stripe/
