$ErrorActionPreference = 'Stop'
$runtime = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
if (Test-Path -LiteralPath $runtime) {
    & $runtime -B (Join-Path $PSScriptRoot 'workflow_v1.py') @args
} else {
    & python -B (Join-Path $PSScriptRoot 'workflow_v1.py') @args
}
exit $LASTEXITCODE
