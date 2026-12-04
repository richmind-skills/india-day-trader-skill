# Installs the India day-trader review board skills into the user's Claude skills folder.
# Run from anywhere:  powershell -ExecutionPolicy Bypass -File board\install.ps1
# Copies board\india-board* to $HOME\.claude\skills\ (replacing older copies of these ten only).
$ErrorActionPreference = "Stop"
$src = $PSScriptRoot
$dst = Join-Path $HOME ".claude\skills"
New-Item -ItemType Directory -Force $dst | Out-Null
$skills = Get-ChildItem $src -Directory -Filter "india-board*"
foreach ($s in $skills) {
    if (-not (Test-Path (Join-Path $s.FullName "SKILL.md"))) { continue }
    $target = Join-Path $dst $s.Name
    if (Test-Path $target) { Remove-Item -Recurse -Force $target }
    Copy-Item -Recurse $s.FullName $target
    Write-Output ("installed  /" + $s.Name)
}
Write-Output ("{0} board skills in {1}. Start a new Claude session, then run /india-board." -f $skills.Count, $dst)
