import typer
import inspect
from bfxpm import __version__
from bfxpm.commands.init_cmd import init_app
from bfxpm.commands.scan import scan
from bfxpm.commands.organize import organize
from bfxpm.commands.clean import clean_app
from bfxpm.commands.env_cmd import env_app
from bfxpm.commands.pipeline_cmd import pipeline_app
from bfxpm.commands.fetch_cmd import fetch_app
from bfxpm.commands.git_cmds import save, history, sync, bump
from bfxpm.commands.tree import tree_cmd
from bfxpm.commands.misc import (
    compress,
    login,
    logout,
    run_history,
    show,
    report,
    update,
    list_projects,
)
from bfxpm.commands.modify import modify
from bfxpm.commands.map_cmd import create_map
from bfxpm.commands.integrity import checksum_app
from bfxpm.commands.flow import flow_app
from bfxpm.commands.deposit import deposit_app
from bfxpm.commands.ai_cmd import ai_app
from bfxpm.commands.notebook import notebook_app


from bfxpm.commands.security_cmd import security_app, scan_secrets_cmd, install_hook_cmd


from bfxpm.utils import console, CONTEXT_SETTINGS


help_text = (
    f"[dim]Developer:[/dim] [bold white]Jyotirmoy Das[/bold white]  •  "
    f"[dim]Maintainer:[/dim] [bold white]Jyotirmoy Das[/bold white]  •  "
    f"[dim]Version:[/dim] [bold #56b6c2]{__version__}[/bold #56b6c2]\n\n"
    f"[dim]Bioinformatician's Project Manager CLI[/dim]"
)

app = typer.Typer(
    help=help_text, 
    rich_markup_mode="rich",
    context_settings=CONTEXT_SETTINGS,
)

@app.callback(invoke_without_command=True)
def callback(ctx: typer.Context):
    """
    Bioinformatician's Project Manager CLI
    """
    if ctx.invoked_subcommand is None:
        header = r"""[bold #56b6c2]
▄ ▐▘  ▄▖▖  ▖   ▄ ▘  ▘  ▐▘         ▗ ▘  ▘    ▌    ▄▖     ▘    ▗   ▖  ▖            
▙▘▜▘▚▘▙▌▛▖▞▌▖  ▙▘▌▛▌▌▛▌▜▘▛▌▛▘▛▛▌▀▌▜▘▌▛▘▌▀▌▛▌ ▛▘  ▙▌▛▘▛▌ ▌█▌▛▘▜▘  ▛▖▞▌▀▌▛▌▀▌▛▌█▌▛▘
▙▘▐ ▞▖▌ ▌▝ ▌▖  ▙▘▌▙▌▌▌▌▐ ▙▌▌ ▌▌▌█▌▐▖▌▙▖▌█▌▌▌ ▄▌  ▌ ▌ ▙▌ ▌▙▖▙▖▐▖  ▌▝ ▌█▌▌▌█▌▙▌▙▖▌ 
                                                       ▙▌                  ▄▌    
[/bold #56b6c2]"""
        console.print(header, soft_wrap=True)
        # If no subcommand, always show help
        console.print(ctx.get_help())
        raise typer.Exit()

from bfxpm.commands.ai_cmd import ai_app

# Alphabetical command registrations
app.add_typer(ai_app, name="ai", help="Agentic AI for bioinformatics project management")
app.command(name="bump")(bump)
app.add_typer(checksum_app, name="checksum", help="Manage data integrity using checksums")
app.add_typer(clean_app, name="clean", help="Manage and clean project disk space")
app.command(name="compress")(compress)
app.add_typer(deposit_app, name="deposit", help="Deposit project data to public repositories")
# Hidden alias for notebook so it does not duplicate in --help
app.add_typer(notebook_app, name="eln", hidden=True)
app.add_typer(env_app, name="env", help="Manage standard bioinformatics environments")
app.add_typer(fetch_app, name="fetch", help="Fetch and route external biological data")
app.add_typer(flow_app, name="flow", help="Record terminal sessions into scripts")
# Hidden backward-compatibility aliases for security commands
app.command(name="guard", hidden=True)(scan_secrets_cmd)
app.command(name="history")(history)
app.command(name="init")(init_app)
app.command(name="install-hook", hidden=True)(install_hook_cmd)
app.command(name="login")(login)
app.command(name="logout")(logout)
app.command(name="map")(create_map)
app.command(name="modify")(modify)
app.add_typer(notebook_app, name="notebook", help="Manage and document bioinformatics lab notebooks")
app.command(name="organize")(organize)
app.add_typer(pipeline_app, name="pipeline", help="Scaffold analysis pipelines")
app.command(name="projects")(list_projects)
app.command(name="report")(report)
app.command(name="run_history")(run_history)
app.command(name="save")(save)
app.command(name="scan")(scan)
app.command(name="scan-secrets", hidden=True)(scan_secrets_cmd)
app.add_typer(security_app, name="security", help="Manage repository security, secrets, and git hooks")
app.command(name="show")(show)
app.command(name="sync")(sync)
app.command(name="tree")(tree_cmd)
app.command(name="update")(update)



def main():
    app()


if __name__ == "__main__":
    main()
