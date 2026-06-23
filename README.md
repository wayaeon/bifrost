# Bifrost

A Claude Code MCP plugin that routes generation tasks to the right model automatically. DeepSeek V4 Pro for code and UI, Gemini 2.5 Flash for visual QA, Claude Opus 4.8 for complex layouts — all via [OpenRouter](https://openrouter.ai/) with a single API key.

## What it does

| Tool | What it's for | Model |
|------|--------------|-------|
| `deepseek_generate` | Large code gen (>80 lines), multi-file features, scaffolding | DeepSeek V4 Pro |
| `design_generate` | UI components with Framer Motion, passes self-critique gate before returning | DeepSeek V4 Pro |
| `design_generate(premium=True)` | Complex UIs — games, PDFs, dense dashboards | Claude Opus 4.8 |
| `design_generate_ab` | Generates two variants in parallel, auto-picks the better one | DeepSeek V4 Pro × 2 |
| `generate_brief` | Creates a `DESIGN.md` brief from your codebase — tokens, palette, motion config | DeepSeek V4 Pro |
| `read_codebase` | Reads all source files into a single context string (mtime-sorted, 400k char cap) | local |
| `score_visual` | Scores a rendered screenshot against the design brief via vision | Gemini 2.5 Flash |
| `get_references` | Returns 5 reference URLs for an aesthetic family to screenshot and inject | local |

## Quality gates

Every `design_generate` call runs an automatic text-level critique before returning. All 5 dimensions (visual hierarchy, motion quality, polish, consistency, density) must score ≥ 7/10 or it retries with feedback, up to 3 times.

After you render the component, call `score_visual` with a screenshot — Gemini vision scores 6 dimensions at a stricter ≥ 8/10 threshold.

## Prerequisites

- [uv](https://docs.astral.sh/uv/getting-started/installation/) — Python package manager
- An [OpenRouter](https://openrouter.ai/) API key (one key covers all models)

## Installation

```bash
git clone https://github.com/wayaeon/bifrost
cd bifrost
```

**Mac / Linux:**
```bash
chmod +x setup.sh
OPENROUTER_API_KEY=your_key_here ./setup.sh
```

**Windows (PowerShell):**
```powershell
$env:OPENROUTER_API_KEY = "your_key_here"
.\setup.ps1
```

The setup script adds the MCP server to `~/.claude/settings.json` and points it at the cloned directory. Restart Claude Code after running it.

### Manual setup

If you prefer, add this to `~/.claude/settings.json`:

```json
{
  "mcpServers": {
    "bifrost": {
      "command": "uv",
      "args": ["run", "--directory", "/absolute/path/to/bifrost/server", "server.py"],
      "env": {
        "OPENROUTER_API_KEY": "your_key_here"
      }
    }
  }
}
```

On first run, `uv` installs dependencies automatically — no `pip install` needed.

## Usage

The included skill (`skills/ai-pipeline/SKILL.md`) tells Claude when and how to use each tool. Once the plugin is loaded, Claude picks the right tool automatically for generation tasks.

### Typical flow for a new feature

```
read_codebase → (generate_brief if no DESIGN.md) → get_references
→ design_generate + deepseek_generate in parallel
→ render → score_visual → retry if pass: false
```

### Aesthetic families

Pass one of these to `generate_brief` and `get_references`:

| Family | Best for |
|--------|----------|
| `data-dense-pro` | Dashboards, analytics, dev tools |
| `editorial-minimalism` | Docs, reading apps, writing tools |
| `terminal-core` | CLI, developer utilities |
| `warm-editorial` | Content, learning, journaling apps |
| `cinematic-dark` | Creative and AI tools |
| `glass-soft-futurism` | Productivity, launchers |
| `playful-color` | Design tools, creative apps |
| `neon-brutalist` | Bold, expressive, editorial |

## Models and routing

All calls go through OpenRouter. To change models, edit `server/config.py`:

```python
MODELS = {
    "code":           "deepseek/deepseek-v4-pro",
    "design":         "deepseek/deepseek-v4-pro",
    "design_premium": "anthropic/claude-opus-4-8",   # premium=True
    "brief":          "deepseek/deepseek-v4-pro",
    "critique":       "deepseek/deepseek-v4-pro",
    "visual_qa":      "google/gemini-2.5-flash",
    "compare":        "deepseek/deepseek-v4-pro",
}
```

Swap any model string to whatever OpenRouter supports — the rest of the code doesn't need to change.

## Project structure

```
bifrost/
├── server/
│   ├── server.py          # FastMCP entry point — 7 tools
│   ├── config.py          # Model routing config
│   ├── agents/
│   │   ├── logic_agent.py   # Code generation
│   │   ├── design_agent.py  # UI generation + critique loop
│   │   └── brief_agent.py   # DESIGN.md generation
│   ├── gates/
│   │   ├── design_gate.py   # Pre-render text critique (≥7/10)
│   │   └── visual_gate.py   # Screenshot QA via Gemini vision (≥8/10)
│   └── utils/
│       ├── openrouter.py    # HTTP client with retry/backoff
│       ├── codebase.py      # Project file reader (mtime-sorted)
│       └── references.py    # Aesthetic family → reference URLs
├── skills/
│   └── ai-pipeline/
│       └── SKILL.md         # Claude skill — loaded automatically
├── setup.sh                 # Mac/Linux installer
└── setup.ps1                # Windows installer
```

## License

MIT
