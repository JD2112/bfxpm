import json
import typer
from pathlib import Path
from rich.table import Table
from rich.panel import Panel
from bfxpm.utils import console, get_project_dir, CONTEXT_SETTINGS
from bfxpm.security import (
    scan_directory,
    scan_staged_git,
    scan_file,
    install_git_hook,
)

security_app = typer.Typer(
    help="Audit, scan, and secure bioinformatics project repositories.",
    rich_markup_mode="rich",
    context_settings=CONTEXT_SETTINGS,
)


def scan_secrets_cmd(
    path: str = typer.Argument(".", help="Directory or file path to scan for secrets"),
    staged: bool = typer.Option(
        False, "--staged", "-s", help="Scan only git staged files before commit"
    ),
    ci: bool = typer.Option(
        False, "--ci", help="CI mode: exit with code 1 if any secrets or sensitive files are found"
    ),
    as_json: bool = typer.Option(
        False, "--json", "-j", help="Output findings as machine-readable JSON"
    ),
):
    """
    Automated secret & credential scanner.
    
    Detects API keys (OpenAI, Gemini, Hugging Face, GitHub PATs, AWS), private keys, 
    connection strings, and unignored sensitive files (.env, .pem, .key).
    """
    target = Path(path).resolve()
    findings = []

    if staged:
        if path != ".":
            repo_dir = target
        else:
            proj = get_project_dir()
            repo_dir = proj if (proj / ".git").exists() else target
        try:
            findings = scan_staged_git(repo_dir)
        except RuntimeError as e:
            console.print(f"[bold red]Security scan failed:[/bold red] {e}")
            raise typer.Exit(1)
    elif target.is_file():
        findings = scan_file(target)
    elif target.is_dir():
        findings = scan_directory(target)
    else:
        console.print(f"[bold red]Path not found:[/bold red] {target}")
        raise typer.Exit(1)

    if as_json:
        typer.echo(json.dumps(findings, indent=2))
        if ci and findings:
            raise typer.Exit(1)
        return

    if not findings:
        console.print(Panel(
            "[bold green]✔ Clean![/bold green] No exposed secrets, credentials, or sensitive files found.",
            title="🛡️ BfxPM Security Scanner",
            border_style="green",
        ))
        return

    # Present findings in a rich table
    console.print(Panel(
        f"[bold red]⚠️  Detected {len(findings)} potential secret(s) or sensitive credential file(s)![/bold red]",
        title="🛡️ BfxPM Security Scanner Alert",
        border_style="red",
    ))

    table = Table(title="Exposed Secrets & Sensitive Items", show_header=True, header_style="bold magenta")
    table.add_column("Rule / Token Type", style="cyan", no_wrap=True)
    table.add_column("Location", style="yellow")
    table.add_column("Masked Preview", style="red")

    for f in findings:
        loc = f"{Path(f['file']).name}:{f['line']}" if f.get('file') else f"Line {f['line']}"
        table.add_row(f["rule"], loc, f["masked"])

    console.print(table)
    console.print("\n[bold yellow]💡 Recommendation:[/bold yellow]")
    console.print("  1. Replace credentials with environment variables (`os.environ[...]` or `.env`).")
    console.print("  2. Add sensitive files to [bold cyan].gitignore[/bold cyan].")
    console.print("  3. If this is a deliberate test fixture, append [bold cyan]# bfxpm:ignore[/bold cyan] to the line.\n")

    if ci:
        raise typer.Exit(1)


def install_hook_cmd(
    path: str = typer.Option(".", "--path", "-p", help="Repository path")
):
    """
    Install automated pre-commit secret scanning hook into .git/hooks/pre-commit.
    """
    repo_dir = Path(path).resolve()
    if not (repo_dir / ".git").exists():
        repo_dir = get_project_dir()

    success, msg = install_git_hook(repo_dir)
    if success:
        console.print(Panel(
            f"[bold green]✔ Pre-commit security hook installed successfully![/bold green]\n\n"
            f"Location: [cyan]{msg}[/cyan]\n"
            f"Every future commit will be automatically screened for API keys and private tokens in < 100ms.",
            title="🛡️ BfxPM Security Gatekeeper",
            border_style="green",
        ))
    else:
        console.print(Panel(
            f"[bold red]Failed to install hook:[/bold red] {msg}",
            title="🛡️ BfxPM Error",
            border_style="red",
        ))
        raise typer.Exit(1)


security_app.command(name="scan-secrets")(scan_secrets_cmd)
security_app.command(name="scan", help="Scan repository for exposed secrets and sensitive files (alias for scan-secrets)")(scan_secrets_cmd)
security_app.command(name="guard", help="Scan repository for exposed secrets and sensitive files (alias for scan-secrets)")(scan_secrets_cmd)
security_app.command(name="install-hook")(install_hook_cmd)
security_app.command(name="hook", help="Install automated pre-commit secret scanning hook (alias for install-hook)")(install_hook_cmd)

# Direct execution entrypoint for hook script fallback
if __name__ == "__main__":
    security_app()
