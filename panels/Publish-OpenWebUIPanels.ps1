<#
.SYNOPSIS
Publish interactive panels.
.DESCRIPTION
Pass tool source and HTML to the rendering script in the running container.
.EXAMPLE
.\Publish-OpenWebUIPanels.ps1
.NOTES
Name: Publish-OpenWebUIPanels.ps1
Component: OpenWebUI
Maintainer: HomeLab
Parameters: None
Execution: Manual
Trigger: Developer
Dependencies: Docker and open-webui
Permissions: Docker access
Inputs: OpenWebUIPanels.py, OpenWebUIPanels.html and OpenWebUIRendering.py
Outputs: Updated panel tool and model settings
Logging: Console
ExitCodes: Returns Docker failure status
SideEffects: Writes the application database
Recovery: Restore the prior database backup
#>
$ErrorActionPreference = 'Stop'
$container = $env:OPENWEBUI_CONTAINER ?? 'open-webui'
$source = Get-Content -Raw (Join-Path $PSScriptRoot 'OpenWebUIPanels.py')
$template = Get-Content -Raw (Join-Path $PSScriptRoot 'OpenWebUIPanels.html')
$publisher = Get-Content -Raw (Join-Path $PSScriptRoot 'OpenWebUIRendering.py')

@(
    'PANEL_SOURCE = ' + (ConvertTo-Json -InputObject $source -Compress)
    'PANEL_HTML = ' + (ConvertTo-Json -InputObject $template -Compress)
    $publisher
) -join "`n" | docker exec -i $container python - --publish-panels
if ($LASTEXITCODE) { exit $LASTEXITCODE }
