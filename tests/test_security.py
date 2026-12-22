import pytest
from pathlib import Path
from typer.testing import CliRunner
from git import Repo
from bfxpm.main import app
from bfxpm.security import (
    scan_file_content,
    scan_file,
    scan_directory,
    install_git_hook,
    mask_secret,
    is_blocked_file,
)

runner = CliRunner()


def test_mask_secret():
    assert mask_secret("short") == "****"
    assert mask_secret("hf_1234567890abcdef1234567890abcdef") == "hf_1***cdef"


def test_is_blocked_file():
    assert is_blocked_file(".env") is True
    assert is_blocked_file(".env.local") is True
    assert is_blocked_file("server.key") is True
    assert is_blocked_file("cert.pem") is True
    assert is_blocked_file("id_rsa") is True
    assert is_blocked_file("id_ed25519") is True
    assert is_blocked_file("credentials.json") is True
    assert is_blocked_file("service_account.json") is True
    assert is_blocked_file("script.py") is False
    assert is_blocked_file("README.md") is False


def test_scan_huggingface_token():
    dummy_hf = "hf_0123456789abcdefghijklmnopqrstuvwx"
    content = f"HF_TOKEN = '{dummy_hf}'\n"
    findings = scan_file_content(content)
    assert len(findings) == 1
    assert findings[0]["rule"] == "Hugging Face Token"
    assert findings[0]["line"] == 1


def test_scan_openai_key():
    dummy_openai = "sk-proj-abcde12345ABCDE12345abcde12345ABCDE"
    content = f"api_key = \"{dummy_openai}\"\n"
    findings = scan_file_content(content)
    assert len(findings) >= 1
    assert any(f["rule"] == "OpenAI API Key" for f in findings)


def test_scan_gemini_key():
    dummy_gemini = "AIzaSyD-1234567890abcdefghijklmnopqrst"
    content = f"GEMINI_KEY = '{dummy_gemini}'\n"
    findings = scan_file_content(content)
    assert len(findings) == 1
    assert findings[0]["rule"] == "Google Gemini / AI Studio Key"


def test_scan_private_key_block():
    private_key_text = (
        "-----BEGIN RSA PRIVATE KEY-----\n"
        "MIIEowIBAAKCAQEA0m...\n"
        "-----END RSA PRIVATE KEY-----\n"
    )
    findings = scan_file_content(private_key_text)
    assert len(findings) == 1
    assert findings[0]["rule"] == "Private Key Block"


def test_inline_ignore_marker():
    dummy_hf = "hf_0123456789abcdefghijklmnopqrstuvwx"
    content = f"HF_TOKEN = '{dummy_hf}'  # bfxpm:ignore\n"
    findings = scan_file_content(content)
    assert len(findings) == 0


def test_scan_directory_and_blocked_files(tmp_path):
    # Create sensitive file
    env_file = tmp_path / ".env"
    env_file.write_text("DB_PASSWORD=supersecretpassword\n")

    # Create script with key
    script_file = tmp_path / "train.py"
    script_file.write_text("token = 'hf_0123456789abcdefghijklmnopqrstuvwx'\n")

    findings = scan_directory(tmp_path)
    assert len(findings) >= 2
    rules = [f["rule"] for f in findings]
    assert "Blocked Sensitive File" in rules
    assert "Hugging Face Token" in rules


def test_install_git_hook(tmp_path):
    Repo.init(tmp_path)
    success, hook_path = install_git_hook(tmp_path)
    assert success is True
    hook_file = Path(hook_path)
    assert hook_file.exists()
    assert "BfxPM Automated Pre-Commit Secret Scanner" in hook_file.read_text()


def test_cli_scan_secrets_clean(tmp_path):
    result = runner.invoke(app, ["scan-secrets", str(tmp_path)])
    assert result.exit_code == 0
    assert "Clean!" in result.stdout


def test_cli_scan_secrets_ci_failure(tmp_path):
    secret_file = tmp_path / "secret.py"
    secret_file.write_text("openai = 'sk-proj-12345678901234567890123456789012'\n")

    # Regular run displays table
    result = runner.invoke(app, ["scan-secrets", str(tmp_path)])
    assert result.exit_code == 0
    assert "Detected 1 potential secret" in result.stdout or "OpenAI API Key" in result.stdout

    # CI run exits with code 1
    result_ci = runner.invoke(app, ["scan-secrets", str(tmp_path), "--ci"])
    assert result_ci.exit_code == 1


def test_cli_install_hook(tmp_path, monkeypatch):
    Repo.init(tmp_path)
    result = runner.invoke(app, ["install-hook", "--path", str(tmp_path)])
    assert result.exit_code == 0
    assert "Pre-commit security hook installed" in result.stdout
    assert (tmp_path / ".git" / "hooks" / "pre-commit").exists()


def test_init_with_security_hook(tmp_path, monkeypatch):
    import os
    original_cwd = Path.cwd()
    os.chdir(tmp_path)
    try:
        result = runner.invoke(
            app,
            [
                "init",
                "--name",
                "secure_project",
                "--author",
                "Security Dev",
                "--yes",
                "--with-git",
                "--with-security-hook",
                "--without-mkdocs",
            ],
        )
        assert result.exit_code == 0
        proj_dir = tmp_path / "secure_project"
        assert (proj_dir / ".git" / "hooks" / "pre-commit").exists()
    finally:
        os.chdir(original_cwd)
