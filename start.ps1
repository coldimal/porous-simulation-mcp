# Launch the stdio service in Ubuntu WSL and forward the requested profiles.
# Example from the repository root: .\start.ps1 -Adsorption -Analysis
param([switch]$ValidationOnly, [switch]$Lazy, [switch]$Adsorption, [switch]$Analysis)
$ErrorActionPreference = 'Stop'
$serverOptions = @()
if ($ValidationOnly) { $serverOptions += '--validation-only' }
if ($Adsorption) { $serverOptions += '--adsorption' }
if ($Analysis) { $serverOptions += "--analysis" }
if ($Lazy) { $serverOptions += '--lazy' }
if ($MyInvocation.ExpectingInput) {
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    $input | & wsl.exe -d Ubuntu --cd $PSScriptRoot -- bash scripts/serve.sh @serverOptions
} else {
    & wsl.exe -d Ubuntu --cd $PSScriptRoot -- bash scripts/serve.sh @serverOptions
}
exit $LASTEXITCODE
