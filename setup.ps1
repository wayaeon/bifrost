# bifrost setup — adds the MCP server to ~/.claude/settings.json
$ErrorActionPreference = "Stop"

$pluginDir = Join-Path $PSScriptRoot "server"
$settingsPath = Join-Path $env:USERPROFILE ".claude\settings.json"

Write-Host "bifrost setup"
Write-Host "Plugin path: $pluginDir"

# Check uv
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host ""
    Write-Host "Error: uv is not installed."
    Write-Host "Install it: https://docs.astral.sh/uv/getting-started/installation/"
    exit 1
}

# Check OPENROUTER_API_KEY
if (-not $env:OPENROUTER_API_KEY) {
    Write-Host ""
    Write-Host "Warning: OPENROUTER_API_KEY is not set in your environment."
    Write-Host "You'll need to add it to $settingsPath manually after setup."
}

# Create ~/.claude if it doesn't exist
$claudeDir = Split-Path $settingsPath
if (-not (Test-Path $claudeDir)) {
    New-Item -ItemType Directory -Force $claudeDir | Out-Null
}

# Merge the MCP server entry
$settings = if (Test-Path $settingsPath) {
    Get-Content $settingsPath -Raw | ConvertFrom-Json
} else {
    [PSCustomObject]@{}
}

if (-not $settings.PSObject.Properties['mcpServers']) {
    $settings | Add-Member -NotePropertyName 'mcpServers' -NotePropertyValue ([PSCustomObject]@{})
}

$serverConfig = [PSCustomObject]@{
    command = "uv"
    args    = @("run", "--directory", $pluginDir, "server.py")
    env     = [PSCustomObject]@{
        OPENROUTER_API_KEY = "`${OPENROUTER_API_KEY}"
    }
}

$settings.mcpServers | Add-Member -NotePropertyName 'bifrost' -NotePropertyValue $serverConfig -Force

$settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8

Write-Host ""
Write-Host "Written to $settingsPath"
Write-Host ""
Write-Host "Done. Restart Claude Code to load the bifrost MCP server."
Write-Host ""
Write-Host "If OPENROUTER_API_KEY is not in your environment, add it to"
Write-Host "$settingsPath under mcpServers.'bifrost'.env"
