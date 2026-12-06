param(
    [string]$DestDir = "C:\Program Files\Common Files\VST3",
    [string]$ArtifactName = "vst3-windows-x64"
)

$ErrorActionPreference = "Stop"

$tempDir = Join-Path $PSScriptRoot "..\dist\vst3"
if (Test-Path $tempDir) {
    Remove-Item -Recurse -Force $tempDir
}
New-Item -ItemType Directory -Force -Path $tempDir | Out-Null

Write-Host "Downloading latest '$ArtifactName' artifact from GitHub Actions..."
$runId = gh run list --workflow "build-vst3.yml" --status success --limit 1 --json databaseId --jq ".[0].databaseId"
if (-not $runId) {
    throw "No successful build-vst3.yml run found."
}

gh run download $runId --name $ArtifactName --dir $tempDir

$vst3Items = Get-ChildItem -Path $tempDir -Filter "*.vst3" -Directory
if (-not $vst3Items) {
    Write-Warning "No .vst3 bundles found in downloaded artifact."
    exit 0
}

foreach ($item in $vst3Items) {
    $target = Join-Path $DestDir $item.Name
    Write-Host "Installing $($item.Name) -> $target"
    Copy-Item -Path $item.FullName -Destination $DestDir -Recurse -Force
}

Write-Host "Done. Run dj-workspace scan_assets.py to update plugins_manifest.json."
