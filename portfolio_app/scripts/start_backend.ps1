Param(
  [string]$BindHost = "127.0.0.1",
  [int]$Port = 8000,
  [switch]$Reload
)

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$target = Join-Path $repoRoot "scripts\start_backend.ps1"

$args = @(
  '-ExecutionPolicy', 'Bypass',
  '-File', $target,
  '-BindHost', $BindHost,
  '-Port', $Port
)

if ($Reload.IsPresent) {
  $args += '-Reload'
}

& powershell @args
