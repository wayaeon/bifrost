---
name: ai-pipeline
description: >
  Multi-model AI generation pipeline. Use when building new UI screens, generating
  large code files (>80 lines), creating DESIGN.md design briefs, scoring rendered
  screenshots against a brief, or reading a project's full codebase into context.
  Triggers on: "build X", "generate X", "redesign X", "create a brief",
  "score this screenshot", "read the codebase".
---

# AI Pipeline

Multi-model generation pipeline via OpenRouter. Each tool routes to the right model automatically — you pick the tool, it handles the rest.

## Tool Selection

| Task | Tool | Model |
|------|------|-------|
| New files >80 lines, multi-file features, scaffolding | `deepseek_generate` | DeepSeek V4 Pro |
| New UI screens, layouts, visual components | `design_generate` | DeepSeek V4 Pro + self-critique gate |
| Complex UIs — games, PDFs, data-dense dashboards | `design_generate(premium=True)` | Claude Opus 4.8 |
| Hero screens or primary views (pick the best of two) | `design_generate_ab` | DeepSeek V4 Pro × 2, auto-picks winner |
| No DESIGN.md exists yet | `generate_brief` | DeepSeek V4 Pro |
| About to call design_generate or deepseek_generate | `read_codebase(path, task=...)` | local — no model call |
| After rendering generated UI in browser | `score_visual` | Gemini 2.5 Flash (vision) |
| About to call design_generate | `get_references` + Chrome MCP screenshot | URLs → screenshot descriptions |

Handle directly without tools: bug fixes, targeted edits <50 lines, code explanation, architecture decisions, anything needing this conversation's context.

## Autonomous Pipeline Sequence

For complete feature requests ("build X", "redesign Y"):

1. `read_codebase(project_path, task="<what you're building>")` → returns a context key (opaque string — do not display it, just pass it along)
2. Check for `DESIGN.md`. If absent: `generate_brief` → write it.
3. `get_references` → Chrome MCP screenshots → build references list
4. `design_generate` + `deepseek_generate` in parallel (if both needed)
5. Preview MCP render → Chrome MCP screenshot → `score_visual`
6. If `score_visual` returns `pass: false`: `design_generate` with critique, repeat up to 3×
7. Write files, run type-check, commit

## Design Aesthetic Families

Pass one of these to `generate_brief` and `get_references`:

| Family | Best for | Reference products |
|--------|----------|--------------------|
| `data-dense-pro` | Dashboards, analytics, dev tools | ClickHouse, Vercel, Linear, Grafana |
| `editorial-minimalism` | Reading apps, docs, writing tools | Notion, Stripe Docs, rauchg.com |
| `terminal-core` | CLI, developer utilities | Warp, Ollama, Charm, Ghostty |
| `warm-editorial` | Content, learning, journaling | Anthropic, Substack, Readwise |
| `cinematic-dark` | Creative and AI tools | Runway, ElevenLabs, Midjourney |
| `glass-soft-futurism` | Productivity, launchers | Arc, Raycast, Craft, Framer |
| `playful-color` | Design tools, creative apps | Figma, Rive, Spline, LottieFiles |
| `neon-brutalist` | Bold, expressive, editorial | The Verge, val.town, Zed, tldraw |

## Quality Gates

**Gate 1 — Text critique (automatic inside `design_generate`):**
Scores generated code on 5 dimensions (visual_hierarchy, motion_quality, polish, consistency, density). All must hit ≥ 7/10. Retries up to 3× with critique feedback if it fails.

**Gate 2 — Visual QA (you call `score_visual` after rendering):**
Gemini 2.5 Flash scores a screenshot on 6 dimensions. All must hit ≥ 8/10. If `pass: false`, call `design_generate` again with the returned critique.

## Design Constraints (enforced in all prompts)

Always: Framer Motion for state changes · CSS custom properties from design tokens · explicit hover/focus/active/disabled states · Lucide React icons · TypeScript (no `any`)

Never: generic card shadows on flat UI · purple/violet gradients (unless in tokens) · backdrop-filter on non-floating elements · Inter/Roboto/Arial/Space Grotesk as primary font

## Environment

Requires `OPENROUTER_API_KEY` in environment. Set it before use.
