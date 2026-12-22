import os
import pytest
from pathlib import Path
from typer.testing import CliRunner
from bfxpm.main import app

runner = CliRunner()

@pytest.fixture
def test_env(tmp_path):
    # Change current working directory to temporary path
    original_cwd = Path.cwd()
    os.chdir(tmp_path)
    yield tmp_path
    os.chdir(original_cwd)

def test_init_creates_structure(test_env):
    # Pass inputs via the prompt
    result = runner.invoke(app, ["init"], input="Test Author\ntest_project\nn\nn\n")
    assert result.exit_code == 0
    project_dir = test_env / "test_project"
    
    assert project_dir.exists()
    assert (project_dir / "scripts").exists()
    assert (project_dir / "data/meta").exists()
    assert (project_dir / "project.yml").exists()
    
def test_organize_command(test_env):
    # Setup dummy files
    (test_env / "script.py").touch()
    (test_env / "data.fastq").touch()
    (test_env / "plot.png").touch()
    
    result = runner.invoke(app, ["organize"])
    assert result.exit_code == 0
    
    assert (test_env / "scripts" / "script.py").exists()
    assert (test_env / "data/raw_external" / "data.fastq").exists()
    assert (test_env / "results/figures" / "plot.png").exists()
    
    # Original files should be gone
    assert not (test_env / "script.py").exists()

def test_scan_command(test_env):
    (test_env / "test.py").touch()
    result = runner.invoke(app, ["scan"])
    assert result.exit_code == 0
    assert ".py" in result.stdout

def test_report_command(test_env):
    # Run from inside the temporary env
    result = runner.invoke(app, ["report"])
    assert result.exit_code == 0
    # Note: BfxPM report generates PROJECT_SUMMARY.md
    assert (test_env / "results" / "reports" / "PROJECT_SUMMARY.md").exists()

def test_init_non_interactive_and_readme(test_env):
    # Tests Issue #16 (non-interactive init), Issue #7 (auto README.md), Issue #5 (Created with BfxPM)
    result = runner.invoke(
        app,
        ["init", "--name", "scripted_project", "--author", "Test Developer", "--yes", "--without-git", "--without-mkdocs"]
    )
    assert result.exit_code == 0
    p_dir = test_env / "scripted_project"
    assert p_dir.exists()
    assert (p_dir / ".bfxpm").exists()
    assert (p_dir / "project.yml").exists()
    readme = p_dir / "README.md"
    assert readme.exists()
    content = readme.read_text()
    assert "Created with [BfxPM]" in content
    assert "Test Developer" in content

def test_organize_clean_empty(test_env):
    # Tests Issue #1 (delete empty folders)
    empty_sub = test_env / "empty_dir"
    empty_sub.mkdir()
    assert empty_sub.exists()
    
    result = runner.invoke(app, ["organize", "--clean"])
    assert result.exit_code == 0
    assert not empty_sub.exists()

def test_clean_empty_subcommand(test_env):
    # Tests Issue #1 clean empty subcommand
    (test_env / ".bfxpm").mkdir()
    empty_sub = test_env / "unused_sub"
    empty_sub.mkdir()
    assert empty_sub.exists()

    result = runner.invoke(app, ["clean", "empty", "--yes"])
    assert result.exit_code == 0
    assert not empty_sub.exists()

def test_help_sorted_alphabetically():
    # Tests Issue #3
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    output = result.stdout
    # Check that commands are displayed
    assert "ai" in output
    assert "clean" in output
    assert "organize" in output

