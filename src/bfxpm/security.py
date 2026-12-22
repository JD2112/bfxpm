import re
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

# Pre-compiled high-precision secret detection patterns
SECRET_PATTERNS = {
    "Hugging Face Token": re.compile(r'\bhf_[a-zA-Z0-9]{34,40}\b'),
    "OpenAI API Key": re.compile(r'\bsk-(?:proj-)?[a-zA-Z0-9_\-]{32,}\b'),
    "Google Gemini / AI Studio Key": re.compile(r'\bAIza[0-9A-Za-z_-]{34,36}\b'),
    "GitHub Personal Access Token": re.compile(r'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{36,255}\b'),
    "GitHub Fine-Grained PAT": re.compile(r'\bgithub_pat_[a-zA-Z0-9_]{22,}\b'),
    "AWS Access Key ID": re.compile(r'\b(AKIA[0-9A-Z]{16})\b'),
    "Private Key Block": re.compile(r'-----BEGIN (?:RSA|EC|DSA|OPENSSH|PGP)?\s*PRIVATE KEY-----'),
    "Database Connection URI": re.compile(r'\b(?:postgres|postgresql|mysql|mongodb(?:\+srv)?):\/\/[^:\s]+:[^@\s]+@[^\s]+'),
    "Generic High-Entropy Key Assignment": re.compile(r'''(?i)\b(?:api[_-]?key|secret|password|auth_token)\s*=\s*['"]([a-zA-Z0-9_\-]{20,})['"]'''),
}

# Sensitive files that should never be tracked in git
BLOCKED_FILENAME_PATTERNS = [
    r'^\.env(?:\..*)?$',               # .env, .env.local, .env.production
    r'^.*\.(?:pem|key|pfx|p12)$',      # certificate / private key files
    r'^id_(?:rsa|ed25519)(?:\.pub)?$', # ssh private keys
    r'^.*_db_config\.ini$',
    r'^(?:credentials|service_account)\.json$',
]

BLOCKED_REGEX = [re.compile(p, re.IGNORECASE) for p in BLOCKED_FILENAME_PATTERNS]

IGNORE_MARKER = "bfxpm:ignore"


def mask_secret(secret: str) -> str:
    """Mask a secret showing only prefix and suffix to prevent terminal log leaks."""
    if len(secret) <= 8:
        return "****"
    return f"{secret[:4]}***{secret[-4:]}"


def is_blocked_file(filename: str) -> bool:
    """Check if a filename matches sensitive file blocklist."""
    name = Path(filename).name
    return any(regex.match(name) for regex in BLOCKED_REGEX)


def scan_file_content(content: str, filename: str = "") -> List[Dict[str, Any]]:
    """
    Scan string content for secrets and high-entropy credentials.
    Supports inline ignore comment `# bfxpm:ignore`.
    """
    findings = []
    lines = content.splitlines()

    for line_idx, line in enumerate(lines, start=1):
        if IGNORE_MARKER in line:
            continue

        for rule_name, pattern in SECRET_PATTERNS.items():
            matches = pattern.finditer(line)
            for m in matches:
                matched_str = m.group(0)
                masked = mask_secret(matched_str)
                safe_snippet = line.strip().replace(matched_str, masked)
                findings.append({
                    "file": filename,
                    "line": line_idx,
                    "rule": rule_name,
                    "snippet": safe_snippet,
                    "masked": masked,
                })

    return findings


def scan_file(file_path: Path) -> List[Dict[str, Any]]:
    """Scan a single file for content secrets and filename blocklist."""
    findings = []
    
    # Check filename
    if is_blocked_file(file_path.name):
        findings.append({
            "file": str(file_path),
            "line": 0,
            "rule": "Blocked Sensitive File",
            "snippet": f"Filename '{file_path.name}' matches security blocklist",
            "masked": file_path.name,
        })

    # Avoid scanning binary files, large binaries, or media
    try:
        if file_path.stat().st_size > 5 * 1024 * 1024:  # Skip files > 5MB
            return findings

        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        findings.extend(scan_file_content(content, filename=str(file_path)))
    except (PermissionError, FileNotFoundError):
        pass

    return findings


def scan_directory(
    root_dir: Path,
    exclude_dirs: Optional[List[str]] = None
) -> List[Dict[str, Any]]:
    """Recursively scan directory for secrets, excluding version control, tests, and caches."""
    if exclude_dirs is None:
        exclude_dirs = [
            ".git", ".venv", "venv", "__pycache__", ".bfxpm", "node_modules", 
            ".pytest_cache", "tests", "notes", "release_stage", "build", "dist"
        ]

    findings = []
    for root, dirs, files in os.walk(root_dir):
        # Exclude directories in-place
        dirs[:] = [d for d in dirs if d not in exclude_dirs]
        for f in files:
            file_path = Path(root) / f
            findings.extend(scan_file(file_path))

    return findings


def scan_staged_git(repo_dir: Path) -> List[Dict[str, Any]]:
    """Scan git staged blobs directly from the index using GitPython (fails closed)."""
    from git import Repo

    try:
        repo = Repo(repo_dir, search_parent_directories=True)
    except Exception as e:
        raise RuntimeError(f"Not a valid Git repository: {repo_dir}") from e

    repo_root = Path(repo.working_tree_dir) if repo.working_tree_dir else repo_dir
    try:
        staged_output = repo.git.diff("--cached", "--name-only", "--diff-filter=ACMR")
        staged_files = [p for p in staged_output.splitlines() if p]
    except Exception:
        # Unborn branch (no HEAD commit yet)
        staged_files = [item[0] for item in repo.index.entries.keys()]

    findings = []
    for rel_path in staged_files:
        if is_blocked_file(Path(rel_path).name):
            findings.append({
                "file": rel_path,
                "line": 0,
                "rule": "Blocked Sensitive File",
                "snippet": f"Filename '{Path(rel_path).name}' matches security blocklist",
                "masked": Path(rel_path).name,
            })

        entry = repo.index.entries.get((rel_path, 0))
        if entry is None:
            full_path = repo_root / rel_path
            if full_path.exists() and full_path.is_file():
                if full_path.stat().st_size <= 5 * 1024 * 1024:
                    with open(full_path, "r", encoding="utf-8", errors="ignore") as f:
                        findings.extend(scan_file_content(f.read(), filename=rel_path))
            continue

        try:
            raw = repo.odb.stream(entry.binsha).read()
        except Exception as e:
            raise RuntimeError(f"Unable to read staged blob for '{rel_path}': {e}") from e

        if len(raw) > 5 * 1024 * 1024:
            continue

        content = raw.decode("utf-8", errors="ignore")
        findings.extend(scan_file_content(content, filename=rel_path))

    return findings


def install_git_hook(repo_dir: Path) -> Tuple[bool, str]:
    """Install bfxpm pre-commit hook into .git/hooks/pre-commit."""
    hooks_dir = repo_dir / ".git" / "hooks"
    if not hooks_dir.parent.exists():
        return False, f"Directory '{repo_dir}' is not a Git repository (.git not found)."

    hooks_dir.mkdir(parents=True, exist_ok=True)
    hook_file = hooks_dir / "pre-commit"

    hook_script = """#!/usr/bin/env bash
# BfxPM Automated Pre-Commit Secret Scanner Hook
# Prevents accidental commits of API keys, tokens, and credentials

echo "🛡️  [BfxPM] Running pre-commit secret scan..."

if command -v bfxpm >/dev/null 2>&1; then
    bfxpm scan-secrets --staged --ci
    EXIT_CODE=$?
elif [ -f "./.venv/bin/bfxpm" ]; then
    ./.venv/bin/bfxpm scan-secrets --staged --ci
    EXIT_CODE=$?
elif [ -f "../.venv/bin/bfxpm" ]; then
    ../.venv/bin/bfxpm scan-secrets --staged --ci
    EXIT_CODE=$?
else
    # Python module fallback
    python3 -m bfxpm.commands.security_cmd scan-secrets --staged --ci 2>/dev/null
    EXIT_CODE=$?
fi

if [ $EXIT_CODE -ne 0 ]; then
    echo "❌ [BfxPM] Commit aborted! Secrets or credentials detected."
    echo "💡 Fix: Move secrets to environment variables, use .gitignore, or append '# bfxpm:ignore' if intentional."
    exit 1
fi

exit 0
"""
    try:
        hook_file.write_text(hook_script)
        # Make hook executable (chmod +x)
        hook_file.chmod(hook_file.stat().st_mode | 0o111)
        return True, str(hook_file)
    except Exception as e:
        return False, str(e)
