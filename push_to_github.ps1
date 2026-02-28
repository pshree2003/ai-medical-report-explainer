# Push project to https://github.com/pshree2003/ai-medical-report-explainer.git
# Run in PowerShell from project folder: .\push_to_github.ps1

Set-Location $PSScriptRoot

# Fetch remote to see if we need to merge
git fetch origin main 2>$null

# If remote has commits we don't have, merge them (e.g. Initial commit README)
$needMerge = git rev-list main..origin/main 2>$null
if ($needMerge) {
    Write-Host "Merging remote main (e.g. Initial commit)..."
    git pull origin main --allow-unrelated-histories --no-edit
}

Write-Host "Pushing to origin main..."
git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host "Done. Check: https://github.com/pshree2003/ai-medical-report-explainer"
} else {
    Write-Host "Push failed. If GitHub asks for login, run in terminal: git push -u origin main"
}
