import typer
from bfxpm.utils import console, smart_prompt, smart_confirm, CONTEXT_SETTINGS
from bfxpm.ai_config import AIConfig

from bfxpm.commands.blueprint_cmd import (
    list_blueprints,
    init_blueprints,
    show_prompt,
    generate_blueprint_doc,
)

ai_app = typer.Typer(help="Agentic AI for bioinformatics project management and specifications", context_settings=CONTEXT_SETTINGS)

blueprint_app = typer.Typer(help="15-Stage AI Blueprint & Specification Suite for AI-assisted development", context_settings=CONTEXT_SETTINGS)
blueprint_app.command("list")(list_blueprints)
blueprint_app.command("init")(init_blueprints)
blueprint_app.command("prompt")(show_prompt)
blueprint_app.command("generate")(generate_blueprint_doc)

ai_app.add_typer(blueprint_app, name="blueprint", help="15-Stage AI Blueprint & Specification Suite")
ai_app.add_typer(blueprint_app, name="spec", help="Alias for AI Blueprint & Specification Suite")

@ai_app.command("setup")
def setup():
    import typer
    from rich.panel import Panel
    """Interactively setup AI service, models, and security."""
    config = AIConfig()
    
    console.print(Panel.fit("BfxPM AI Setup Assistant", style="bold green"))
    
    # 1. Provide Context on Privacy
    console.print("\n[bold]Privacy Notice:[/bold]")
    console.print("To keep data in the [bold blue]EU[/bold blue], use local execution with [bold]Ollama[/bold] or EU-hosted [bold]Mistral[/bold].")

    # 2. Choose Provider
    provider_options = [
        ("ollama", "ollama (local)"),
        ("mistral", "mistral (EU cloud default)"),
        ("gemini", "gemini"),
        ("openai", "openai"),
        ("anthropic", "anthropic"),
        ("groq", "groq"),
        ("custom", "custom (any LiteLLM / OpenAI-compatible API model)"),
    ]
    console.print("\n[bold]Select AI Provider:[/bold] (Type 'q' to quit)")
    for i, (_, label) in enumerate(provider_options):
        console.print(f"[{i+1}] {label}")

    choice = smart_prompt("Select choice", default="1")
    try:
        provider = provider_options[int(choice) - 1][0]
    except (ValueError, IndexError):
        provider = "ollama"

    # GDPR / Data Privacy Notice for Cloud Providers
    if provider == "mistral":
        console.print(Panel(
            "[bold blue]EU Cloud Provider (GDPR)[/bold blue]\n"
            "You have selected [bold cyan]mistral[/bold cyan] (EU-hosted default cloud provider).\n"
            "Prompts and project metadata will be sent to Mistral's API servers.",
            title="ℹ️ Privacy Notice",
            border_style="blue"
        ))
        confirm = smart_confirm("Do you want to proceed with Mistral?", default=True)
        if not confirm:
            console.print("[yellow]Setup aborted by user.[/yellow]")
            return
    elif provider != "ollama":
        console.print(Panel(
            "[bold red]Data Privacy Warning (GDPR)[/bold red]\n"
            f"You have selected [bold cyan]{provider}[/bold cyan] as your AI provider.\n"
            "This service may process data [bold red]outside the EU[/bold red]. Prompts, project metadata, "
            "and file structures may be transmitted to external servers.\n\n"
            "By proceeding, you acknowledge that your research data may leave the EU region.",
            title="⚠️ Privacy Alert",
            border_style="red"
        ))
        confirm = smart_confirm("Do you want to proceed with this cloud provider?", default=False)
        if not confirm:
            console.print("[yellow]Setup aborted by user to maintain data residency.[/yellow]")
            return

    config.provider = provider

    # Provider-specific settings
    defaults = {
        "ollama": ("gemma2:2b", None),
        "mistral": ("mistral-large-latest", "Mistral API Key"),
        "gemini": ("gemini-2.5-flash", "Gemini API Key"),
        "openai": ("gpt-4o", "OpenAI API Key"),
        "anthropic": ("claude-sonnet-4-5", "Anthropic API Key"),
        "groq": ("llama-3.3-70b-versatile", "Groq API Key"),
        "custom": ("openai/gpt-4o-mini", "API Key (leave blank if not required)"),
    }

    default_model, key_label = defaults.get(provider, ("gemma2:2b", None))

    if provider == "custom":
        base_url = smart_prompt(
            "API Base URL (optional, e.g. https://openrouter.ai/api/v1 or http://localhost:8000/v1)",
            default=config.api_base or "",
        )
        config.api_base = base_url.strip() or None
    else:
        config.api_base = None

    if key_label:
        existing_key = config.get_api_key(provider)
        key_prompt = f"Insert your {key_label}"
        if existing_key:
            key_prompt += " (leave blank to keep current)"

        default_key = "" if (existing_key or provider == "custom") else None
        api_key = smart_prompt(key_prompt, password=True, default=default_key)
        if api_key and api_key != "":
            config.set_api_key(provider, api_key)

    if provider == "custom":
        model = smart_prompt(
            "Select model ID (e.g. openrouter/..., deepseek/..., openai/<model>)",
            default=default_model,
        )
    else:
        model = smart_prompt(f"Select model for {provider}", default=default_model)
    config.model = model

    # 3. Safety Settings
    auto_backup = smart_confirm("Enable automatic backups before destructive actions?", default=True)
    config.set_safety_setting("auto_backup", auto_backup)
    
    config.save()
    console.print("[bold green]Success![/bold green] Configuration saved to .bfxpm/ai_config.yaml")

@ai_app.command("ask")
def ask(prompt: str = typer.Argument(..., help="The question or task for the AI")):
    import typer
    from rich.panel import Panel
    from rich.markdown import Markdown
    from bfxpm.ai_client import AIClient
    from bfxpm.agents.bio_agent import BioAssistant
    
    config = AIConfig()
    client = AIClient(config)
    
    try:
        if not client.test_connection():
            console.print("[red]Error:[/red] Could not connect to AI service. Run 'bfxpm ai setup' first.")
            return

        assistant = BioAssistant(config, client)
        response = assistant.run(prompt)
    except (RuntimeError, ImportError) as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)

    console.print(Panel(Markdown(str(response)), title="Final Answer", border_style="blue"))

@ai_app.command("chat")
def chat():
    import typer
    from rich.panel import Panel
    from rich.markdown import Markdown
    from bfxpm.ai_client import AIClient
    from bfxpm.agents.bio_agent import BioAssistant
    
    config = AIConfig()
    client = AIClient(config)
    
    try:
        if not client.test_connection():
            console.print("[red]Error:[/red] Could not connect to AI service. Run 'bfxpm ai setup' first.")
            return

        assistant = BioAssistant(config, client)
    except (RuntimeError, ImportError) as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        raise typer.Exit(1)

    console.print(Panel("Welcome to [bold cyan]BfxPMAI Chat[/bold cyan]\nType 'exit' to quit.", border_style="green"))

    while True:
        user_input = typer.prompt("You")
        if user_input.lower() in ["exit", "quit"]:
            break

        try:
            response = assistant.run(user_input)
        except (RuntimeError, ImportError) as e:
            console.print(f"[bold red]Error:[/bold red] {e}")
            raise typer.Exit(1)
        # Note: smolagents CodeAgent prints the thought panels internally
        console.print(Panel(Markdown(str(response)), title="BioAssistant Final Answer", border_style="blue"))
