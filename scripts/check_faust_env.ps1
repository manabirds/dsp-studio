$ErrorActionPreference = "Continue"

Write-Host "=== FAUST / VST3 Build Environment Check ==="

$faustExe = "C:\Program Files\Faust\bin\faust.exe"
if (Test-Path $faustExe) {
    $ver = & $faustExe --version | Select-Object -First 1
    Write-Host "[OK] FAUST: $ver ($faustExe)"
} else {
    Write-Host "[MISSING] FAUST not found at $faustExe"
}

foreach ($cmd in @("cmake", "ninja", "g++", "cl", "msbuild")) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($found) {
        Write-Host "[OK] ${cmd}: $($found.Source)"
    } else {
        Write-Host "[MISSING] ${cmd} not in PATH"
    }
}

$vst3Dir = "C:\Program Files\Common Files\VST3"
if (Test-Path $vst3Dir) {
    Write-Host "[OK] VST3 Install Dir: $vst3Dir"
} else {
    Write-Host "[MISSING] VST3 Install Dir: $vst3Dir"
}
