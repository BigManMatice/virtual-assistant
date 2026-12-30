# Create NOVA milestones and issues on GitHub from JSON data.
# Requires `gh` authenticated with write access to BigManMatice/virtual-assistant.
#
# Usage: .\scripts\create-nova-github-tracking.ps1

$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$dataPath = Join-Path $scriptDir "nova-tracking-data.json"

if (-not (Test-Path $dataPath)) {
    Write-Error "Data file not found: $dataPath"
    exit 1
}

$data = Get-Content $dataPath -Raw | ConvertFrom-Json
$repo = $data.repo

Write-Host "==> Creating milestones and issues on $repo" -ForegroundColor Cyan

foreach ($m in $data.milestones) {
    $milestoneTitle = $m.title
    $milestoneDesc = $m.description

    Write-Host "==> Creating milestone: $milestoneTitle" -ForegroundColor Yellow

    # Create milestone (ignore if already exists)
    $mResult = gh milestone create --title "$milestoneTitle" --repo $repo --description "$milestoneDesc" 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  (may already exist, continuing)" -ForegroundColor DarkGray
    }

    foreach ($i in $m.issues) {
        $issueTitle = $i.title
        $issueBody = $i.body

        gh issue create --repo $repo --title "$issueTitle" --body "$issueBody" --milestone "$milestoneTitle" | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [+] $issueTitle" -ForegroundColor Green
        } else {
            Write-Host "  [!] FAILED: $issueTitle" -ForegroundColor Red
        }
    }
}

Write-Host "==> Done." -ForegroundColor Cyan
