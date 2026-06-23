#!/usr/bin/env bash
# bifrost setup — adds the MCP server to ~/.claude/settings.json
set -e

PLUGIN_DIR="$(cd "$(dirname "$0")/server" && pwd)"
SETTINGS="$HOME/.claude/settings.json"

echo "bifrost setup"
echo "Plugin path: $PLUGIN_DIR"

# Check uv
if ! command -v uv &>/dev/null; then
  echo ""
  echo "Error: uv is not installed."
  echo "Install it: https://docs.astral.sh/uv/getting-started/installation/"
  exit 1
fi

# Check OPENROUTER_API_KEY
if [ -z "$OPENROUTER_API_KEY" ]; then
  echo ""
  echo "Warning: OPENROUTER_API_KEY is not set in your environment."
  echo "You'll need to add it to ~/.claude/settings.json manually after setup."
fi

# Create ~/.claude if it doesn't exist
mkdir -p "$HOME/.claude"

# Merge the MCP server entry into settings.json using Python (available via uv)
python3 - <<PYEOF
import json, os, sys

settings_path = os.path.expanduser("$SETTINGS")
plugin_dir = "$PLUGIN_DIR"

try:
    with open(settings_path) as f:
        settings = json.load(f)
except FileNotFoundError:
    settings = {}

settings.setdefault("mcpServers", {})
settings["mcpServers"]["bifrost"] = {
    "command": "uv",
    "args": ["run", "--directory", plugin_dir, "server.py"],
    "env": {
        "OPENROUTER_API_KEY": "\${OPENROUTER_API_KEY}"
    }
}

with open(settings_path, "w") as f:
    json.dump(settings, f, indent=2)

print(f"Written to {settings_path}")
PYEOF

echo ""
echo "Done. Restart Claude Code to load the bifrost MCP server."
echo ""
echo "If OPENROUTER_API_KEY is not in your shell environment, add it to"
echo "~/.claude/settings.json under mcpServers.bifrost.env."
