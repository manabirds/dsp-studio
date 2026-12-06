param(
    [string]$ProjectId = (gcloud config get-value project),
    [string]$Region = "asia-northeast1",
    [string]$ServiceName = "dsp-studio-api"
)

$ErrorActionPreference = "Stop"

Write-Host "Deploying $ServiceName to Cloud Run (project=$ProjectId, region=$Region)..."

gcloud run deploy $ServiceName `
    --source "$PSScriptRoot" `
    --project $ProjectId `
    --region $Region `
    --platform managed `
    --allow-unauthenticated `
    --port 8080 `
    --memory 512Mi
