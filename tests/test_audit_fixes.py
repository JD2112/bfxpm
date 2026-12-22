import json
import os
import stat
import subprocess
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
import yaml
from git import Repo
from typer.testing import CliRunner

from bfxpm.ai_config import AIConfig
from bfxpm.main import app

runner = CliRunner()


def _in_dir(tmp_path: Path):
    class _Ctx:
        def __enter__(self):
            self.orig = Path.cwd()
            os.chdir(tmp_path)
            return tmp_path

        def __exit__(self, *args):
            os.chdir(self.orig)

    return _Ctx()


def test_organize_double_extensions(tmp_path):
    with _in_dir(tmp_path):
        (tmp_path / "reads.fastq.gz").touch()
        (tmp_path / "variants.vcf.gz").touch()
        (tmp_path / "bundle.tar.gz").touch()
        (tmp_path / "Makefile").touch()

        res = runner.invoke(app, ["organize"])
        assert res.exit_code == 0
        assert (tmp_path / "data" / "raw_external" / "reads.fastq.gz").exists()
        assert (tmp_path / "data" / "raw_internal" / "variants.vcf.gz").exists()
        assert (tmp_path / "data" / "raw_external" / "bundle.tar.gz").exists()
        assert (tmp_path / "scripts" / "Makefile").exists()


def test_init_preserves_bfxpm_readme_link(tmp_path):
    with _in_dir(tmp_path):
        res = runner.invoke(
            app,
            [
                "init",
                "--name", "proj_a",
                "--author", "Alice Smith",
                "--github-user", "alicesmith",
                "--with-git",
                "--without-mkdocs",
                "--without-security-hook",
                "--yes",
            ],
        )
        assert res.exit_code == 0
        readme = (tmp_path / "proj_a" / "README.md").read_text()
        assert "https://github.com/JD2112/bfxpm" in readme
        assert "https://github.com/alicesmith/bfxpm" not in readme


def test_clean_empty_under_hidden_parent(tmp_path):
    proj = tmp_path / ".hidden_parent" / "proj"
    (proj / ".bfxpm").mkdir(parents=True)
    empty = proj / "empty_folder"
    empty.mkdir()

    with _in_dir(proj):
        res = runner.invoke(app, ["clean", "empty", "--yes"])
        assert res.exit_code == 0
        assert not empty.exists()


def test_security_json_masks_snippet(tmp_path):
    raw_token = "hf_0123456789abcdefghijklmnopqrstuvwx"  # bfxpm:ignore
    target = tmp_path / "cfg.py"
    target.write_text(f"TOKEN = '{raw_token}'\n")

    res = runner.invoke(app, ["security", "scan", "--json", str(target)])
    assert res.exit_code == 0
    assert raw_token not in res.stdout
    data = json.loads(res.stdout)
    assert len(data) == 1
    assert raw_token not in data[0]["snippet"]
    assert "hf_0***uvwx" in data[0]["snippet"]


def test_security_staged_reads_git_index_and_fails_closed(tmp_path):
    # Non-git dir fails closed
    non_git = tmp_path / "not_a_repo"
    non_git.mkdir()
    res_fail = runner.invoke(app, ["security", "scan", "--staged", "--ci", str(non_git)])
    assert res_fail.exit_code == 1

    # Stage a secret, overwrite disk copy with clean text, verify index is still caught
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    repo = Repo.init(repo_dir)
    with repo.config_writer() as cw:
        cw.set_value("user", "name", "Test")
        cw.set_value("user", "email", "test@example.com")
        cw.set_value("commit", "gpgSign", "false")
        cw.set_value("tag", "gpgSign", "false")

    secret_file = repo_dir / "app.py"
    raw_token = "hf_0123456789abcdefghijklmnopqrstuvwx"  # bfxpm:ignore
    secret_file.write_text(f"KEY = '{raw_token}'\n")
    repo.index.add(["app.py"])
    secret_file.write_text("KEY = 'clean'\n")

    res_staged = runner.invoke(app, ["security", "scan", "--staged", "--ci", str(repo_dir)])
    assert res_staged.exit_code == 1
    assert raw_token not in res_staged.stdout


def test_map_rollback_blocks_traversal_and_duplicates(tmp_path):
    with _in_dir(tmp_path):
        (tmp_path / "dir_a").mkdir()
        (tmp_path / "dir_b").mkdir()
        (tmp_path / "dir_a" / "dup.txt").write_text("a")
        (tmp_path / "dir_b" / "dup.txt").write_text("b")
        (tmp_path / "dir_a" / "unique.txt").write_text("u")

        map_file = tmp_path / "map.json"
        map_file.write_text(json.dumps({
            "files": ["../escape.txt", "orig/dup.txt", "orig/unique.txt"]
        }))

        res = runner.invoke(app, ["map", "--rollback", str(map_file), "--force"])
        assert res.exit_code == 0
        assert not (tmp_path.parent / "escape.txt").exists()
        assert (tmp_path / "dir_a" / "dup.txt").exists()
        assert (tmp_path / "dir_b" / "dup.txt").exists()
        assert (tmp_path / "orig" / "unique.txt").exists()


def test_checksum_generate_verify_and_blocks_traversal(tmp_path):
    (tmp_path / ".bfxpm").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "reads.txt").write_text("ACGT")

    with _in_dir(tmp_path):
        assert runner.invoke(app, ["checksum", "generate"]).exit_code == 0
        assert runner.invoke(app, ["checksum", "verify"]).exit_code == 0

        # Tamper with checksums.md5 to attempt path traversal
        (tmp_path / "checksums.md5").write_text("d41d8cd98f00b204e9800998ecf8427e  ../outside.txt\n")
        res = runner.invoke(app, ["checksum", "verify"])
        assert res.exit_code == 1
        assert "SECURITY ERROR" in res.stdout


def test_deposit_prepare_blocks_secrets_and_no_self_zip(tmp_path):
    (tmp_path / ".bfxpm").mkdir()
    (tmp_path / "results").mkdir()
    (tmp_path / "README.md").write_text("ok")

    with _in_dir(tmp_path):
        # Output inside subdirectory must not zip itself
        res_ok = runner.invoke(app, ["deposit", "prepare", "--output", "results/bundle.zip"])
        assert res_ok.exit_code == 0
        with zipfile.ZipFile(tmp_path / "results" / "bundle.zip") as zf:
            assert "results/bundle.zip" not in zf.namelist()
            assert "README.md" in zf.namelist()

        # Adding a .env file blocks deposition by default
        (tmp_path / ".env").write_text("SECRET=123\n")
        res_block = runner.invoke(app, ["deposit", "prepare", "--output", "results/bundle2.zip"])
        assert res_block.exit_code == 1


def test_fetch_sra_and_sync_reject_flag_injection(tmp_path):
    res_sra = runner.invoke(app, ["fetch", "sra", "--exec=evil"])
    assert res_sra.exit_code != 0

    (tmp_path / ".bfxpm").mkdir()
    (tmp_path / "data").mkdir()
    with _in_dir(tmp_path):
        res_sync = runner.invoke(app, ["sync", "--data", "--remote", "-e sh"])
        assert res_sync.exit_code == 1


def test_bump_works_on_minimal_repo(tmp_path):
    (tmp_path / ".bfxpm").mkdir()
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "demo"\nversion = "0.1.0"\n')
    (tmp_path / "CHANGELOG.md").write_text("# Changelog\n\n## [0.1.0] - 2026-01-01\n")

    repo = Repo.init(tmp_path)
    with repo.config_writer() as cw:
        cw.set_value("user", "name", "Test")
        cw.set_value("user", "email", "test@example.com")
        cw.set_value("commit", "gpgSign", "false")
        cw.set_value("tag", "gpgSign", "false")
    repo.index.add(["pyproject.toml", "CHANGELOG.md"])
    repo.index.commit("feat: initial commit")

    with _in_dir(tmp_path):
        res = runner.invoke(app, ["bump"])
        assert res.exit_code == 0
        assert 'version = "0.2.0"' in (tmp_path / "pyproject.toml").read_text()
        assert "## [0.2.0]" in (tmp_path / "CHANGELOG.md").read_text()
        assert "v0.2.0" in [t.name for t in repo.tags]


def test_notebook_sync_preserves_python_yaml_tags(tmp_path):
    (tmp_path / ".bfxpm").mkdir()
    (tmp_path / "docs").mkdir()
    mkdocs_content = (
        "site_name: Demo\n"
        "nav:\n"
        "  - Home: index.md\n"
        "markdown_extensions:\n"
        "  - pymdownx.superfences:\n"
        "      custom_fences:\n"
        "        - name: mermaid\n"
        "          class: mermaid\n"
        "          format: !!python/name:pymdownx.superfences.fence_code_format\n"
    )
    (tmp_path / "mkdocs.yml").write_text(mkdocs_content)

    with _in_dir(tmp_path):
        assert runner.invoke(app, ["notebook", "new", "Tagged Sync"]).exit_code == 0
        res = runner.invoke(app, ["notebook", "sync"])
        assert res.exit_code == 0
        updated = (tmp_path / "mkdocs.yml").read_text()
        assert "Lab Notebook" in updated
        assert "!!python/name:pymdownx.superfences.fence_code_format" in updated


def test_blueprint_generate_calls_generate_response(tmp_path):
    (tmp_path / ".bfxpm").mkdir()
    mock_client = MagicMock()
    mock_client.test_connection.return_value = True
    mock_client.generate_response.return_value = "# Generated PRD\n"

    with _in_dir(tmp_path), patch("bfxpm.ai_client.AIClient", return_value=mock_client):
        res = runner.invoke(app, ["ai", "blueprint", "generate", "01"])
        assert res.exit_code == 0
        mock_client.generate_response.assert_called_once()
        out = tmp_path / "docs" / "specs" / "01_PRD.md"
        assert out.exists()
        assert out.read_text() == "# Generated PRD\n"


def test_projects_html_escapes_script_tag(tmp_path):
    proj = tmp_path / "proj1"
    proj.mkdir()
    (proj / "project.yml").write_text(
        yaml.dump({"project_name": "<script>alert(1)</script>", "author": "<b>Bob</b>"})
    )
    res = runner.invoke(app, ["projects", str(tmp_path), "--html"])
    assert res.exit_code == 0
    html_out = (tmp_path / "projects_index.html").read_text()
    assert "<script>alert(1)</script>" not in html_out
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_out
    assert "&lt;b&gt;Bob&lt;/b&gt;" in html_out


def test_update_fails_on_nonzero_pip_exit():
    fake_proc = subprocess.CompletedProcess(args=[], returncode=1, stdout="", stderr="network error")
    with patch("subprocess.run", return_value=fake_proc):
        res = runner.invoke(app, ["update"])
        assert res.exit_code == 1
        assert "Update failed" in res.stdout


def test_ai_config_permissions_0600(tmp_path):
    (tmp_path / ".bfxpm").mkdir()
    with _in_dir(tmp_path):
        cfg = AIConfig()
        cfg.set_api_key("gemini", "dummy-value")
        cfg.save()
        mode = stat.S_IMODE(cfg.config_path.stat().st_mode)
        assert mode == 0o600


def test_tree_does_not_leak_less_env(tmp_path):
    (tmp_path / "file.txt").touch()
    prev = os.environ.pop("LESS", None)
    try:
        res = runner.invoke(app, ["tree", str(tmp_path), "--pager"])
        assert res.exit_code == 0
        assert "LESS" not in os.environ
    finally:
        if prev is not None:
            os.environ["LESS"] = prev


def test_login_logout_removed():
    res = runner.invoke(app, ["--help"])
    assert res.exit_code == 0
    assert " login " not in res.stdout
    assert " logout " not in res.stdout


def test_ai_setup_custom_provider_and_api_base(tmp_path):
    (tmp_path / ".bfxpm").mkdir()
    with _in_dir(tmp_path):
        # Choice 7 = custom, confirm = y, api_base, api_key, model_id, auto_backup = y
        res = runner.invoke(
            app,
            ["ai", "setup"],
            input="7\ny\nhttps://openrouter.ai/api/v1\ndummy-custom-key\nopenrouter/meta-llama/llama-3.3-70b-instruct\ny\n",
        )
        assert res.exit_code == 0
        cfg_path = tmp_path / ".bfxpm" / "ai_config.yaml"
        assert cfg_path.exists()
        assert stat.S_IMODE(cfg_path.stat().st_mode) == 0o600
        cfg = yaml.safe_load(cfg_path.read_text())
        assert cfg["provider"] == "custom"
        assert cfg["api_base"] == "https://openrouter.ai/api/v1"
        assert cfg["model"] == "openrouter/meta-llama/llama-3.3-70b-instruct"
        assert cfg["keys"]["custom"] == "dummy-custom-key"


def test_ai_setup_mistral_eu_default_and_gemini_default(tmp_path):
    (tmp_path / ".bfxpm").mkdir()
    with _in_dir(tmp_path):
        # Choice 2 = mistral (EU cloud default), confirm = y, api_key, accept default model, auto_backup = y
        res = runner.invoke(
            app,
            ["ai", "setup"],
            input="2\ny\ndummy-mistral-key\n\ny\n",
        )
        assert res.exit_code == 0
        assert "outside the EU" not in res.stdout
        assert "EU Cloud Provider" in res.stdout
        cfg = yaml.safe_load((tmp_path / ".bfxpm" / "ai_config.yaml").read_text())
        assert cfg["provider"] == "mistral"
        assert cfg["model"] == "mistral-large-latest"
        assert cfg["api_base"] is None

    ai_cmd_src = (Path(__file__).parent.parent / "src" / "bfxpm" / "commands" / "ai_cmd.py").read_text()
    assert '"gemini": ("gemini-2.5-flash"' in ai_cmd_src

