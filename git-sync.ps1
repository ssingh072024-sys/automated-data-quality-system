param(
    [Parameter(Mandatory = $true)]
    [string]$Message
)
Write-Host "`nStarting GitHub Sync..." -ForegroundColor Cyan
# Check Git repository
git rev-parse --show-toplevel
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Git repository not found!" -ForegroundColor Red
    exit 1
}
# Stage all non-ignored project changes
git add -A
if ($LASTEXITCODE -ne 0) {
    Write-Host "Error while staging files." -ForegroundColor Red
    exit 1
}
# Check whether there are changes
git diff --cached --quiet
if ($LASTEXITCODE -eq 0) {
    Write-Host "No new changes to upload." -ForegroundColor Yellow
    exit 0
}
# Create commit
git commit -m $Message
if ($LASTEXITCODE -ne 0) {
    Write-Host "Commit failed. Please check the error." -ForegroundColor Red
    exit 1
}
# Push to GitHub
git push
if ($LASTEXITCODE -ne 0) {
    Write-Host "Push failed. Your commit is saved locally." -ForegroundColor Red
    exit 1
}
Write-Host "`nSuccessfully synced with GitHub!" -ForegroundColor Green
