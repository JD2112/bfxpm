import os
import json
import yaml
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
    
    # Initialize a bfxpm project structure so get_project_dir resolves correctly
    (tmp_path / ".bfxpm").mkdir(parents=True, exist_ok=True)
    (tmp_path / "notebooks").mkdir(parents=True, exist_ok=True)
    
    # Write a dummy project.yml
    project_config = {
        "project_name": "test_project",
        "author": "Test Author",
        "version": "1.0.0",
        "description": "Test project"
    }
    with open(tmp_path / "project.yml", "w") as f:
        yaml.dump(project_config, f)
        
    yield tmp_path
    os.chdir(original_cwd)

def test_notebook_new(test_env):
    # Create new entry
    result = runner.invoke(app, ["notebook", "new", "my-first-analysis", "--template", "rnaseq"])
    assert result.exit_code == 0
    assert "Created Markdown notebook entry" in result.stdout
    
    # Verify file existence
    notebooks = list((test_env / "notebooks").glob("*.md"))
    assert len(notebooks) == 1
    assert "my_first_analysis" in notebooks[0].name
    
    # Verify JSON sidecar
    json_sidecar = notebooks[0].with_suffix(".json")
    assert json_sidecar.exists()
    
    with open(json_sidecar, "r") as f:
        meta = json.load(f)
        assert meta["title"] == "my-first-analysis"
        assert "rnaseq" in meta["tags"]
        assert meta["author"] == "Test Author"
        
    # Verify metadata.json index
    meta_json = test_env / "notebooks" / "metadata.json"
    assert meta_json.exists()
    with open(meta_json, "r") as f:
        index = json.load(f)
        assert len(index) == 1
        assert index[0]["title"] == "my-first-analysis"

def test_notebook_list(test_env):
    # Create an entry first
    runner.invoke(app, ["notebook", "new", "Test Analysis"])
    
    # List entries
    result = runner.invoke(app, ["notebook", "list"])
    assert result.exit_code == 0
    assert "Test Analysis" in result.stdout

def test_notebook_capture(test_env):
    # Create entry
    runner.invoke(app, ["notebook", "new", "Test Analysis"])
    
    # Create a mock data file in the project
    (test_env / "data").mkdir(exist_ok=True)
    mock_data = test_env / "data" / "sample.fastq"
    mock_data.write_text("dummy sequencing data")
    
    # Capture modified files
    result = runner.invoke(app, ["notebook", "capture"])
    assert result.exit_code == 0
    assert "sample.fastq" in result.stdout
    
    # Verify data file checksum is recorded
    notebooks = list((test_env / "notebooks").glob("*.json"))
    # Exclude metadata.json
    sidecars = [n for n in notebooks if n.name != "metadata.json"]
    assert len(sidecars) == 1
    
    with open(sidecars[0], "r") as f:
        meta = json.load(f)
        assert len(meta["data_inputs"]) > 0
        captured_paths = [item["path"] for item in meta["data_inputs"]]
        assert "data/sample.fastq" in captured_paths
        
        # Find the sample.fastq entry in captured data inputs
        fastq_entry = next(item for item in meta["data_inputs"] if item["path"] == "data/sample.fastq")
        assert fastq_entry["sha256"] != ""


def test_notebook_convert(test_env):
    # Create entry
    runner.invoke(app, ["notebook", "new", "Test Analysis"])
    md_files = list((test_env / "notebooks").glob("*.md"))
    assert len(md_files) == 1
    
    # Convert to qmd
    result = runner.invoke(app, ["notebook", "convert", str(md_files[0])])
    assert result.exit_code == 0
    assert "Converted" in result.stdout
    
    qmd_files = list((test_env / "notebooks").glob("*.qmd"))
    assert len(qmd_files) == 1
    assert qmd_files[0].stem == md_files[0].stem

def test_notebook_sync(test_env):
    # Create dummy mkdocs.yml and docs/ directory
    (test_env / "docs").mkdir(exist_ok=True)
    mkdocs_config = {"site_name": "Test Site", "nav": [{"Home": "index.md"}]}
    with open(test_env / "mkdocs.yml", "w") as f:
        yaml.dump(mkdocs_config, f)
        
    runner.invoke(app, ["notebook", "new", "Test Sync"])
    
    # Sync notebooks
    result = runner.invoke(app, ["notebook", "sync"])
    assert result.exit_code == 0
    assert "Successfully synced" in result.stdout
    
    # Check that it copied files to docs/notebooks/
    assert (test_env / "docs" / "notebooks").exists()
    synced_mds = list((test_env / "docs" / "notebooks").glob("*.md"))
    assert len(synced_mds) == 1
    
    # Check that mkdocs.yml was updated
    with open(test_env / "mkdocs.yml", "r") as f:
        config = yaml.safe_load(f)
        nav_keys = [list(item.keys())[0] for item in config["nav"]]
        assert "Lab Notebook" in nav_keys

def test_notebook_templates(test_env):
    # Test templates listing
    result = runner.invoke(app, ["notebook", "templates", "list"])
    assert result.exit_code == 0
    assert "daily" in result.stdout
    assert "rnaseq" in result.stdout
    
    # Test templates creation
    create_result = runner.invoke(app, ["notebook", "templates", "create", "my-custom-seq"])
    assert create_result.exit_code == 0
    assert "Created local template" in create_result.stdout
    
    # Verify local file template was created
    local_template = test_env / "notebooks" / "templates" / "my_custom_seq.md"
    assert local_template.exists()
    
    # List again to verify it is shown as local
    list_result = runner.invoke(app, ["notebook", "templates", "list"])
    assert list_result.exit_code == 0
    assert "my_custom_seq" in list_result.stdout
    assert "local" in list_result.stdout

def test_notebook_script_scanning(test_env):
    # Setup a dummy script containing 'DESeq2' key tool under scripts/
    scripts_dir = test_env / "scripts"
    scripts_dir.mkdir(exist_ok=True)
    
    dummy_script = scripts_dir / "analyze_de.R"
    dummy_script.write_text("""
library(DESeq2)
# Step 1: load counts
counts <- read.csv("counts.csv")
# Step 2: run model
dds <- DESeqDataSetFromMatrix(counts, colData, design=~condition)
    """)
    
    # Create new entry with rnaseq template
    result = runner.invoke(app, ["notebook", "new", "DE-Analysis", "--template", "rnaseq"])
    assert result.exit_code == 0
    
    # Verify the note has script summary inserted
    notebooks = list((test_env / "notebooks").glob("*.md"))
    assert len(notebooks) == 1
    
    content = notebooks[0].read_text()
    assert "analyze_de.R" in content
    assert "Matched via keyword heuristics" in content
    assert "deseq2" in content.lower()


