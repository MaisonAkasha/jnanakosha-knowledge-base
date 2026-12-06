# Jnanakosha installer for Windows (PowerShell 5.1 or 7). macOS and Linux: installer.sh.
# Makes the 4 Jnanakosha skills visible to Claude Code and Codex as directory junctions to this folder
# (no admin rights needed; a `git pull` updates them). Never overwrites a skill that does not belong to this kit.
# Never deletes anything: with -Force, a foreign skill of the same name is moved to
# $HOME\.config\jnanakosha\replaced\, only after you asked for it.
#
#   powershell -ExecutionPolicy Bypass -File installer.ps1 [-Force]

param([switch]$Force)
$ErrorActionPreference = 'Stop'

$Kit = Split-Path -Parent $MyInvocation.MyCommand.Path
$Config = Join-Path $HOME '.config\jnanakosha'
New-Item -ItemType Directory -Force -Path $Config | Out-Null
Set-Content -Path (Join-Path $Config 'kit') -Value $Kit -Encoding UTF8 -NoNewline

$Skills = @('jnanakosha', 'jnanakosha-setup', 'jnanakosha-add', 'jnanakosha-voice')
$Roots = @((Join-Path $HOME '.agents\skills'), (Join-Path $HOME '.claude\skills'))

foreach ($root in $Roots) {
    New-Item -ItemType Directory -Force -Path $root | Out-Null
    foreach ($s in $Skills) {
        $target = Join-Path $root $s
        $source = Join-Path $Kit "skills\$s"
        if (Test-Path -LiteralPath $target) {
            $item = Get-Item -LiteralPath $target -Force
            $points = @($item.Target) -join ''
            if ($item.LinkType -and ($points -eq $source)) { continue }   # already ours
            if (-not $Force) {
                Write-Host "Warning: $target already exists and does not belong to this kit: left untouched (rerun with -Force to move it aside and replace it)."
                continue
            }
            $aside = Join-Path $Config 'replaced'
            New-Item -ItemType Directory -Force -Path $aside | Out-Null
            Move-Item -LiteralPath $target -Destination (Join-Path $aside ("$s-" + (Get-Date -Format 'yyyyMMddHHmmss')))
        }
        New-Item -ItemType Junction -Path $target -Target $source | Out-Null
    }
}

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command py -ErrorAction SilentlyContinue }
if (-not $py) {
    Write-Host 'Python 3.10 or later is needed: install it from https://www.python.org/downloads/windows/ (tick "Add python.exe to PATH").'
}
Write-Host 'Jnanakosha installed. Restart Claude Code (or Codex) and type: /jnanakosha-setup'
