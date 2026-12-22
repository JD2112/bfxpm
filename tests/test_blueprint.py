import os
import pytest
from pathlib import Path
from typer.testing import CliRunner
from bfxpm.main import app
from bfxpm.commands.blueprint_cmd import get_template_path, BLUEPRINT_STEPS

runner = CliRunner()


def test_blueprint_steps_count():
    assert len(BLUEPRINT_STEPS) == 15


def test_get_template_path():
    p1 = get_template_path("01")
    assert p1 is not None
    assert p1.name == "01_PRD.md"

    p6 = get_template_path("agents")
    assert p6 is not None
    assert p6.name == "06_AGENTS.md"

    p12 = get_template_path("12_mcp")
    assert p12 is not None
    assert p12.name == "12_MCP.md"


def test_cli_ai_blueprint_list():
    result = runner.invoke(app, ["ai", "blueprint", "list"])
    assert result.exit_code == 0
    assert "01_PRD.md" in result.stdout
    assert "06_AGENTS.md" in result.stdout
    assert "12_MCP.md" in result.stdout
    assert "15_DEBUGGING.md" in result.stdout


def test_cli_ai_blueprint_prompt():
    result = runner.invoke(app, ["ai", "blueprint", "prompt", "06"])
    assert result.exit_code == 0
    assert "AI Agent Systems" in result.stdout or "AGENTS.md" in result.stdout
    assert "senior AI Agent Systems architect" in result.stdout


def test_cli_ai_blueprint_init(tmp_path):
    original_cwd = Path.cwd()
    os.chdir(tmp_path)
    try:
        # Create a mock .bfxpm directory so get_project_dir detects tmp_path
        (tmp_path / ".bfxpm").mkdir()

        result = runner.invoke(app, ["ai", "blueprint", "init", "--dir", "docs/specs", "--yes"])
        assert result.exit_code == 0
        assert "AI Blueprint Suite initialized successfully!" in result.stdout

        specs_dir = tmp_path / "docs" / "specs"
        assert specs_dir.exists()
        assert (specs_dir / "01_PRD.md").exists()
        assert (specs_dir / "06_AGENTS.md").exists()
        assert (specs_dir / "12_MCP.md").exists()
        assert (specs_dir / "15_DEBUGGING.md").exists()

        # Check total count of md files scaffolded
        md_files = list(specs_dir.glob("*.md"))
        assert len(md_files) == 15
    finally:
        os.chdir(original_cwd)


def test_cli_ai_spec_alias():
    result = runner.invoke(app, ["ai", "spec", "list"])
    assert result.exit_code == 0
    assert "01_PRD.md" in result.stdout
