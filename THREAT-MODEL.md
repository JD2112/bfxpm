# Threat model: BfxPM (`bfxpm`)
<!-- threat-model-format: 1 -->

## System
`bfxpm` is an open-source Python command-line tool (MIT License) for scaffolding, organizing, tracking, and archiving bioinformatics research projects.
It runs locally with the invoking user's OS privileges on developer workstations, institutional Linux servers, or HPC clusters, with optional integrations for Git, `rsync`, SRA-Toolkit (`fastq-dump`), MkDocs, and local (Ollama) or cloud (Gemini, OpenAI, Anthropic, Groq, Mistral) LLM providers.
The package ships `src/bfxpm/**` (configured by `pyproject.toml` and `conda/meta.yaml`); `tests/`, `docs/`, `assets/`, and `.github/` do not ship in the Python wheel.
There is no network server or multi-tenant daemon (`bfxpm` is single-user per invocation). (assumed)

## Principals
- P1 Untrusted repository or dataset provider: author of a cloned Git repository, shared project folder, `bfxpm_structure_map_*.json`, `checksums.md5`, `project.yml`, or `.bfxpm/ai_config.yaml` that an operator runs `bfxpm` inside. Controls: filenames, symlinks, file contents, YAML/JSON metadata, git history, and prompt-injection text in workspace files. Trusted for: nothing.
- P2 External LLM provider or model output: cloud LLM API (`google-genai`, `litellm`) or local Ollama server. Controls: generated text, summaries, and Python code executed by `smolagents.CodeAgent`. Trusted for: advisory text and non-destructive assistance only (not trusted to run destructive actions without user confirmation). (assumed)
- P3 External data or package remote: SRA (`fastq-dump`), remote SSH/`rsync` host, Git remote, or PyPI. Controls: downloaded files and remote responses. Trusted for: serving requested datasets or packages.
- P4 Local operator: authenticated OS user running `bfxpm` in their own workspace. Controls: CLI arguments, flags, environment variables, API keys, and confirmation prompts. Trusted for: intentional file organization, deletions, commits, and pushes within their workspace.

## Assets
- A1 Local credentials and API keys: GitHub/cloud token (`~/.bfxpm_credentials`), LLM provider API keys (`.bfxpm/ai_config.yaml` and env vars), and secrets inside project repositories.
- A2 Research and raw biological data integrity: raw sequencing files (`data/raw_internal/`, `data/raw_external/`), analysis scripts, and lab notebooks against silent corruption, overwrite, or unconfirmed deletion.
- A3 Operator shell and workstation privileges: preventing arbitrary command or code execution triggered by untrusted workspace content (`P1`) or model output (`P2`).
- A4 Repository and deposition hygiene: preventing accidental leakage of credentials, `.env` files, private keys, or sensitive data to public Git remotes or public repositories (Zenodo, FigShare, Dryad).

## Wanted
- W1 Arbitrary command or Python code execution triggered by untrusted workspace files, filenames, metadata, or prompt injection. Where: S1, S2, S3, S4. Why: running `bfxpm` inside a collaborator's or downloaded repository must not compromise the operator's account (A3). (assumed)
- W2 Path traversal or arbitrary file overwrite/deletion outside the active project directory during organize, rollback, compress, clean, notebook sync, or checksum verification. Where: S1, S3, S4. Why: protects raw research data and host files outside the project (A2). (assumed)
- W3 Credential exposure, weak credential storage, or secret-scanner bypass allowing API keys or `.env`/private-key files to leak to terminals, Git remotes, or LLM providers. Where: S1, S2, S3. Why: protects operator tokens and prevents accidental public leaks (A1, A4). (assumed)
- W4 Silent destructive file actions or bypass of user confirmation / backup controls during AI-assisted operations. Where: S2. Why: prevents loss of irreplaceable bioinformatics datasets (A2). (assumed)
- W5 CI workflow compromise via untrusted pull requests. Where: S5. Why: protects repository integrity and release supply chain (A4). (assumed)

## Not wanted
<!-- Add entries here once the owners review this draft and decide which classes are accepted risks or out of scope (include Reason and Source for each). -->

## Validation
- V1 Every finding must name the principal (`P1`–`P4`), the concrete input or file they control, the exact call chain from CLI command or entry point to the sink, and the security impact on an asset (`A1`–`A4`).
- V2 Findings involving `P4` alone (self-inflicted harm where the operator intentionally passes malicious flags to their own shell without crossing a trust boundary from `P1`/`P2`/`P3`) are not actionable unless they silently bypass an explicit safety or secret-protection guarantee. (assumed)
- V3 Run `.venv/bin/pytest -v` for unit tests and `.venv/bin/bfxpm security scan --ci .` for secret-scanner checks.

## Surfaces
### S1 CLI Entry Point & Workspace File Operations
- paths: `src/bfxpm/main.py`, `src/bfxpm/utils.py`, `src/bfxpm/commands/init_cmd.py`, `src/bfxpm/commands/organize.py`, `src/bfxpm/commands/clean.py`, `src/bfxpm/commands/modify.py`, `src/bfxpm/commands/map_cmd.py`, `src/bfxpm/commands/scan.py`, `src/bfxpm/commands/tree.py`, `src/bfxpm/commands/misc.py`, `src/bfxpm/commands/env_cmd.py`, `src/bfxpm/commands/pipeline_cmd.py`
- reached by: P1, P4
- input: CLI arguments and flags, directory trees, filenames, `bfxpm_structure_map_*.json`, `project.yml`, shell history (`~/.bash_history`, `~/.zsh_history`).
- invariants:
  - I1 Core project files (`project.yml`, `README.md`, `logs.qmd`, `.gitignore`) are excluded from automatic file relocation. Enforced: `src/bfxpm/commands/organize.py` `organize`.
  - I2 Deleting the original folder after `bfxpm compress` requires explicit user confirmation. Enforced: `src/bfxpm/commands/misc.py` `compress`.
  - I3 File restoration in `bfxpm map --rollback` prompts before each move unless `--force` is specified. Enforced: `src/bfxpm/commands/map_cmd.py` `create_map`.
- sinks: `shutil.move`, `shutil.rmtree`, `tarfile.open`, writes to `~/.bfxpm_credentials` and workspace files, `subprocess` calls in `update` and `tree`.

### S2 Agentic AI, Tool Execution & Safety Layer
- paths: `src/bfxpm/agents/**`, `src/bfxpm/ai_client.py`, `src/bfxpm/ai_config.py`, `src/bfxpm/safety.py`, `src/bfxpm/commands/ai_cmd.py`, `src/bfxpm/commands/blueprint_cmd.py`
- reached by: P1, P2, P4
- input: user queries, `.bfxpm/ai_config.yaml`, workspace filenames and metadata (`project_tracker.yaml`, `pyproject.toml`, `project.yml`), and LLM responses/generated code.
- invariants:
  - I4 `.bfxpm/ai_config.yaml` is loaded with `yaml.safe_load`. Enforced: `src/bfxpm/ai_config.py` `AIConfig._load`.
  - I5 Project file listing tool excludes `.git`, `.venv`, and `.bfxpm` paths and caps output at 100 entries. Enforced: `src/bfxpm/agents/tools.py` `list_project_files`.
  - I6 Destructive-action confirmation helper prompts the operator and creates timestamped backups under `.bfxpm/backups/`, ensuring `.bfxpm/backups/` is added to `.gitignore`. Enforced: `src/bfxpm/safety.py` `SafetyLayer.confirm_destructive_action`, `SafetyLayer.create_backup`.
- sinks: `smolagents.CodeAgent.run` (Python code execution), outbound LLM API requests carrying workspace context and API keys, `os.environ` mutations, writes to `.bfxpm/ai_config.yaml`.

### S3 Secret Scanning, Git Sync, Integrity & Data Transfer
- paths: `src/bfxpm/security.py`, `src/bfxpm/commands/security_cmd.py`, `src/bfxpm/commands/git_cmds.py`, `src/bfxpm/commands/integrity.py`, `src/bfxpm/commands/deposit.py`, `src/bfxpm/commands/flow.py`, `src/bfxpm/commands/fetch_cmd.py`
- reached by: P1, P3, P4
- input: repository files, staged Git index entries, `checksums.md5`, CLI options (`--remote`, `srr`), external SRA downloads.
- invariants:
  - I7 Detected secrets are masked to prefix/suffix before terminal display. Enforced: `src/bfxpm/security.py` `mask_secret`.
  - I8 `bfxpm sync` checks tracked/staged files against sensitive filename patterns and requires explicit confirmation (default false) before pushing. Enforced: `src/bfxpm/commands/git_cmds.py` `sync`.
  - I9 External transfer commands (`fastq-dump`, `rsync`) invoke `subprocess.run` with argument lists rather than `shell=True`. Enforced: `src/bfxpm/commands/fetch_cmd.py` `fetch_sra`, `src/bfxpm/commands/git_cmds.py` `sync`.
- sinks: `repo.remotes.origin.push`, `subprocess.run` (`rsync`, `fastq-dump`), `.git/hooks/pre-commit` script installation, file reads from `checksums.md5`.

### S4 Electronic Lab Notebook & Documentation Sync
- paths: `src/bfxpm/commands/notebook.py`, `src/bfxpm/assets/**`
- reached by: P1, P2, P4
- input: notebook titles/tags, modified workspace files and analysis scripts, local templates under `notebooks/templates/`, optional LLM script summaries, `mkdocs.yml`.
- invariants:
  - I10 Notebook titles are sanitized to lowercase alphanumeric/underscore slugs prior to filename construction. Enforced: `src/bfxpm/commands/notebook.py` `slugify`.
  - I11 System hardware probes use fixed `subprocess.check_output` argument lists without `shell=True`. Enforced: `src/bfxpm/commands/notebook.py` `get_system_info`.
- sinks: writes in `notebooks/` and `docs/notebooks/`, `mkdocs.yml` modifications, outbound LLM summarization of local scripts (`get_ai_script_summary`).

### S5 CI & Pre-Commit Automation
- paths: `.github/workflows/**`, `.pre-commit-config.yaml`, `pyproject.toml`, `conda/meta.yaml`
- reached by: P1, P4
- input: pull request diffs and repository files scanned by CI and pre-commit hooks.
- invariants:
  - I12 Push and pull-request workflows run the secret scanner in CI failure mode (`--ci`). Enforced: `.github/workflows/security.yml` `security-audit`.
  - I13 Pre-commit configuration runs staged secret scanning on every commit. Enforced: `.pre-commit-config.yaml` `bfxpm-security-scan`.
- sinks: GitHub Actions runner execution of `pip install -e .` and `pytest`.

## Global invariants
- G1 Secret scanning skips `.git`, `.venv`, `__pycache__`, and `.bfxpm` directories and masks any matched credential before display. Enforced: `src/bfxpm/security.py` `scan_directory`, `mask_secret`.

