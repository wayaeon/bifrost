"""
Bifrost MCP Server
Exposes design, code generation, brief, codebase, and visual QA tools to Claude.
"""
import os
import asyncio
import json
from mcp.server.fastmcp import FastMCP

from agents.logic_agent import run_logic_agent
from agents.design_agent import run_design_agent
from agents.brief_agent import generate_design_brief
from gates.visual_gate import score_screenshot
from utils.codebase import read_project_context, write_context_cache, resolve_context
from utils.references import get_reference_urls
from utils.openrouter import call_openrouter
from config import MODELS

mcp = FastMCP("bifrost")

def _api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY environment variable not set")
    return key


@mcp.tool()
async def deepseek_generate(task: str, context: str = "") -> str:
    """Delegate large code generation (>80 lines, multi-file, scaffolding) to DeepSeek V4 Pro.

    Args:
        task: What to build — be specific about types, interfaces, file location.
        context: Key returned by read_codebase, or raw code snippets.
    Returns:
        Generated TypeScript/React code ready to apply.
    """
    resolved = await asyncio.to_thread(resolve_context, context)
    return await run_logic_agent(task=task, context=resolved, api_key=_api_key())


@mcp.tool()
async def design_generate(
    task: str,
    context: str = "",
    references: list[str] = [],
    premium: bool = False,
) -> str:
    """Generate a UI component via DeepSeek V4 Pro with self-critique gate.

    Args:
        task: Component to build — describe visual requirements and data shape.
        context: Key returned by read_codebase, or raw codebase snippets.
        references: Reference screenshot descriptions from get_references tool.
        premium: True = Claude Opus 4.8 (best for games, PDFs, complex desktop UIs).
    Returns:
        React + TypeScript component with Framer Motion, passing self-critique gate.
    """
    resolved = await asyncio.to_thread(resolve_context, context)
    return await run_design_agent(
        task=task,
        context=resolved,
        references=references,
        premium=premium,
        api_key=_api_key(),
    )


@mcp.tool()
async def design_generate_ab(
    task: str, context: str = "", premium: bool = False
) -> str:
    """Generate TWO design variants in parallel, return the better one.
    Use for hero screens and primary data views where quality is paramount.

    Args:
        task: Component to build.
        context: Key returned by read_codebase, or raw codebase snippets.
        premium: True = Claude Opus 4.8 for both variants.
    Returns:
        The better variant with winner label prepended as a comment.
    """
    resolved = await asyncio.to_thread(resolve_context, context)

    variant_a, variant_b = await asyncio.gather(
        run_design_agent(task, resolved, [], premium, _api_key()),
        run_design_agent(task, resolved, [], premium, _api_key()),
    )

    def _critique(code: str) -> str:
        for line in code.splitlines():
            if "CRITIQUE:" in line:
                return line.strip()
        return code[:300]

    pick = await call_openrouter(
        model=MODELS["compare"],
        messages=[{
            "role": "user",
            "content": (
                f"Task: {task}\n\n"
                f"Variant A self-critique: {_critique(variant_a)}\n"
                f"Variant B self-critique: {_critique(variant_b)}\n\n"
                "Respond with ONLY: WINNER: A or WINNER: B"
            ),
        }],
        api_key=_api_key(),
        temperature=0.1,
        max_tokens=10,
    )
    label = "A" if "A" in pick.upper() else "B"
    return f"// design_generate_ab: WINNER {label}\n{variant_a if label == 'A' else variant_b}"


@mcp.tool()
async def read_codebase(project_path: str, task: str = "") -> str:
    """Read project source files and return a context key for use in generation tools.

    Always pass task= — it selects only relevant files (~10k tokens) instead of
    the full codebase (~100k tokens), cutting generation costs by ~90%.
    Results are disk-cached: repeated calls with the same project and task are instant.

    Args:
        project_path: Absolute path to the project root.
        task: What you're building — used to select relevant files. Always provide this.
    Returns:
        A context key — pass it directly as the 'context' arg to design_generate
        or deepseek_generate. Do NOT read or display its contents.
    """
    context = await asyncio.to_thread(read_project_context, project_path, task)
    return write_context_cache(context)


@mcp.tool()
async def generate_brief(
    project_name: str,
    project_path: str,
    aesthetic_family: str,
) -> str:
    """Autonomously generate a DESIGN.md brief from project context.

    Args:
        project_name: Human-readable project name.
        project_path: Absolute path — used to read codebase for token extraction.
        aesthetic_family: One of: data-dense-pro, editorial-minimalism, terminal-core,
                         warm-editorial, cinematic-dark, glass-soft-futurism,
                         playful-color, neon-brutalist.
    Returns:
        DESIGN.md content as a string. Write this to {project_path}/DESIGN.md.
    """
    context = await asyncio.to_thread(
        read_project_context, project_path, "", 80_000
    )
    return await generate_design_brief(
        project_name=project_name,
        context=context,
        aesthetic_family=aesthetic_family,
        api_key=_api_key(),
    )


@mcp.tool()
async def score_visual(screenshot_path: str, design_brief: str) -> str:
    """Score a rendered screenshot against the design brief via Gemini vision.

    Args:
        screenshot_path: Absolute path to the PNG screenshot.
        design_brief: Contents of DESIGN.md or a description of the design intent.
    Returns:
        JSON string with dimension scores, overall, critique, and pass (true/false).
        'pass' = true when all dimensions >= 8. If false, retry design_generate with critique.
    """
    result = await score_screenshot(
        screenshot_path=screenshot_path,
        design_brief=design_brief,
        api_key=_api_key(),
    )
    return json.dumps(result, indent=2)


@mcp.tool()
def get_references(aesthetic_family: str) -> str:
    """Get reference URLs for an aesthetic family. Screenshot these with Chrome MCP.

    Args:
        aesthetic_family: e.g. 'data-dense-pro', 'terminal-core', 'warm-editorial'
    Returns:
        JSON list of URLs to screenshot for design reference injection.
    """
    urls = get_reference_urls(aesthetic_family)
    return json.dumps(urls)


if __name__ == "__main__":
    mcp.run()
