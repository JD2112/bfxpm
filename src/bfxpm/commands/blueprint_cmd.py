import os
import shutil
import typer
from pathlib import Path
from typing import Optional, List, Dict, Tuple
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown
from bfxpm.utils import console, get_project_dir, smart_confirm

TEMPLATES_DIR = Path(__file__).parent.parent / "assets" / "blueprint-templates"

BLUEPRINT_STEPS: List[Tuple[str, str, str]] = [
    ("01_PRD", "Product Requirements Document", "Core problem, value proposition, user stories, scope"),
    ("02_DESIGN", "Design System & UI/UX", "Visual tokens, color palette, typography, responsive behavior"),
    ("03_ARCHITECTURE", "System Architecture", "Tech stack selection, data flow, folder hierarchy"),
    ("04_DATABASE", "Database & Backend Model", "Schema design, tables/collections, indexes, migrations"),
    ("05_API", "API Specification", "REST/GraphQL endpoints, payload contracts, status codes"),
    ("06_AGENTS", "AI Agent Systems", "Agent definitions, system prompts, tool bindings, handoffs"),
    ("07_README", "Project Overview & Docs", "Developer quickstart, onboarding, architecture synopsis"),
    ("08_IMPLEMENTATION", "Implementation Plan", "Milestone breakdown, execution checklist, dependencies"),
    ("09_SETUP_INSTALLATION", "Environment Setup", "Conda/Docker/Pixi recipes, dependency locks, env vars"),
    ("10_FEATURE_DEVELOPMENT", "Feature Development", "Granular specifications for core business logic & features"),
    ("11_AUTHENTICATION_SECURITY", "Auth & Security Hardening", "Access control, token lifecycle, secrets management"),
    ("12_MCP", "Model Context Protocol (MCP)", "MCP server connections, exposed tool schemas, protocols"),
    ("13_INTEGRATIONS", "External Integrations", "Third-party APIs, biological databases (NCBI/EBI), cloud S3"),
    ("14_TESTING_QC", "Testing & Quality Control", "Unit/integration suites, benchmark fixtures, QC assertions"),
    ("15_DEBUGGING", "Debugging & Troubleshooting", "Diagnostic playbook, error signatures, log interpretation"),
]

def get_template_path(step_id: str) -> Optional[Path]:
    """Find template path matching step prefix or name."""
    clean_id = step_id.lower().replace("-", "_")
    for f in TEMPLATES_DIR.glob("*.md"):
        stem = f.stem.lower()
        if stem.startswith(clean_id) or clean_id in stem:
            return f
    return None

def list_blueprints():
    """Display table of all 15 Blueprint & Specification stages."""
    table = Table(
        title="🤖 BfxPM AI Blueprint & Specification Suite (15 Stages)",
        show_header=True,
        header_style="bold magenta",
    )
    table.add_column("Step #", style="cyan", width=6)
    table.add_column("File Name", style="green", width=30)
    table.add_column("Topic", style="yellow", width=30)
    table.add_column("Purpose", style="dim")

    for idx, (name, topic, purpose) in enumerate(BLUEPRINT_STEPS, start=1):
        table.add_row(f"{idx:02d}", f"{name}.md", topic, purpose)

    console.print(table)
    console.print("\n[bold cyan]How to use with AI:[/bold cyan]")
    console.print("  • Run [bold green]bfxpm ai blueprint init[/bold green] to scaffold all 15 specs into your project.")
    console.print("  • Run [bold green]bfxpm ai blueprint prompt <step>[/bold green] to view/copy the exact system prompt for your AI.")
    console.print("  • Run [bold green]bfxpm ai blueprint generate <step>[/bold green] to have your configured AI generate the document!\n")

def init_blueprints(
    target_dir: str = typer.Option("docs/specs", "--dir", "-d", help="Directory where blueprint specifications will be saved"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Overwrite existing files without prompting"),
):
    """Scaffold all 15 AI Blueprint and Specification templates into the project."""
    project_dir = get_project_dir()
    dest_path = (project_dir / target_dir).resolve()
    dest_path.mkdir(parents=True, exist_ok=True)

    copied = 0
    skipped = 0

    for f in sorted(TEMPLATES_DIR.glob("*.md")):
        dest_file = dest_path / f.name
        if dest_file.exists() and not yes:
            if not smart_confirm(f"{dest_file.name} exists. Overwrite?", default=False):
                skipped += 1
                continue
        shutil.copy(f, dest_file)
        copied += 1

    console.print(Panel(
        f"[bold green]✔ AI Blueprint Suite initialized successfully![/bold green]\n\n"
        f"Location: [cyan]{dest_path}[/cyan]\n"
        f"Scaffolded: [bold green]{copied}[/bold green] templates (Skipped: {skipped})\n\n"
        f"You can now interrogate your AI tools (Antigravity, Cursor, Claude) or run:\n"
        f"  [bold cyan]bfxpm ai blueprint prompt 06_AGENTS[/bold cyan]",
        title="🤖 BfxPM AI Blueprint Scaffolding",
        border_style="green",
    ))

def show_prompt(
    step: str = typer.Argument(..., help="Step number or name (e.g. '01', '06_AGENTS', 'mcp')")
):
    """View and extract the exact AI System Prompt for a specific blueprint stage."""
    tpl = get_template_path(step)
    if not tpl:
        console.print(f"[bold red]Unknown step:[/bold red] '{step}'. Run [bold cyan]bfxpm ai blueprint list[/bold cyan] to see available steps.")
        raise typer.Exit(1)

    content = tpl.read_text()
    console.print(Panel(
        f"[bold cyan]AI System Prompt for {tpl.stem}[/bold cyan]\n"
        f"[dim]Copy and paste this prompt directly into your AI chat or agent prompt.[/dim]",
        border_style="cyan",
    ))
    console.print(content)

def generate_blueprint_doc(
    step: str = typer.Argument(..., help="Step number or name to generate (e.g. '01', '06_AGENTS')"),
    idea: Optional[str] = typer.Option(None, "--idea", "-i", help="Project idea or objective to guide the AI generation"),
    output: Optional[str] = typer.Option(None, "--output", "-o", help="Output file path"),
):
    """Synthesize a blueprint specification document using the active AI client."""
    from bfxpm.ai_config import AIConfig
    from bfxpm.ai_client import AIClient

    config = AIConfig()
    client = AIClient(config)

    tpl = get_template_path(step)
    if not tpl:
        console.print(f"[bold red]Unknown step:[/bold red] '{step}'.")
        raise typer.Exit(1)

    if not client.test_connection():
        console.print(f"[bold yellow]Notice:[/bold yellow] No active AI provider configured. Run [bold cyan]bfxpm ai setup[/bold cyan] first.")
        console.print(f"Printing the AI prompt template instead:\n")
        show_prompt(step)
        return

    project_dir = get_project_dir()
    proj_name = project_dir.name
    template_content = tpl.read_text()

    context_prompt = f"""
You are working on the bioinformatics project: '{proj_name}'.
Project Context / User Idea: {idea or 'A bioinformatics analysis tool and reproducible workflow manager.'}

Follow the instructions in this specification prompt:
---
{template_content}
---

Generate the complete, high-quality, professional markdown document for this project.
"""
    console.print(f"[cyan]Generating {tpl.stem} with AI provider ({config.provider})...[/cyan]")
    try:
        response = client.generate_response([{"role": "user", "content": context_prompt}])
        dest_file = Path(output) if output else project_dir / "docs" / "specs" / tpl.name
        dest_file.parent.mkdir(parents=True, exist_ok=True)
        dest_file.write_text(response)
        console.print(Panel(
            f"[bold green]✔ Blueprint document generated successfully![/bold green]\nSaved to: [cyan]{dest_file}[/cyan]",
            title=f"🤖 {tpl.stem} Generated",
            border_style="green",
        ))
    except Exception as e:
        console.print(f"[bold red]AI Generation failed:[/bold red] {e}")
        raise typer.Exit(1)
