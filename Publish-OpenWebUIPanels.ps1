$ErrorActionPreference = 'Stop'
$source = Get-Content -Raw (Join-Path $PSScriptRoot 'open-webui-panels.py')
$template = Get-Content -Raw (Join-Path $PSScriptRoot 'open-webui-panels.html')
$publisher = Get-Content -Raw (Join-Path $PSScriptRoot 'open-webui-rendering.py')

@(
    'PANEL_SOURCE = ' + (ConvertTo-Json -InputObject $source -Compress)
    'PANEL_HTML = ' + (ConvertTo-Json -InputObject $template -Compress)
    $publisher
) -join "`n" | docker exec -i open-webui python - --publish-panels
if ($LASTEXITCODE) { exit $LASTEXITCODE }
