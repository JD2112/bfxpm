# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2026-12-22

### Added
- **Electronic Lab Notebook (`bfxpm notebook`)**: Create, list, capture modified files/checksums, convert entries to Quarto (`.qmd`), and sync notebooks to MkDocs, backed by 10 domain templates.
- **AI Blueprint Suite (`bfxpm ai blueprint` / `spec`)**: 15-stage AI specification templates with `list`, `init`, `prompt`, and `generate` subcommands.
- **Repository Security (`bfxpm security`)**: Secret and credential scanner (`scan` / `guard`), pre-commit hook installer (`hook`), GitHub Actions security workflow, and `THREAT-MODEL.md`.
- **Non-interactive Initialization & Cleanup**: Scriptable `bfxpm init --yes` flags, automatic `README.md` generation with `bfxpm` version attribution, and `bfxpm clean empty` / `organize --clean-empty`.
- **CI, Pre-commit & Regression Tests**: Added GitHub Actions test matrix (`.github/workflows/ci.yml`, Python 3.10–3.13 on Ubuntu/macOS), `.pre-commit-config.yaml`, and 17 regression tests in `tests/test_audit_fixes.py` (55 tests total).

### Changed
- **Lightweight Core & Optional Extras (#20)**: Trimmed core dependencies to `typer`, `rich`, `pyyaml`, and `GitPython` (removed unused `python-dotenv`); moved AI SDKs (`google-genai`, `smolagents`, `ollama`, `litellm`) to `bfxpm[ai]` and `mkdocs-material` to `bfxpm[docs]` (plus `bfxpm[all]`) with lazy imports and clear install hints.
- **CLI Architecture**: Deduplicated root commands into domain groups (`security`, `notebook` with hidden `eln` alias), sorted help alphabetically, and enabled `-h` alongside `--help` globally.
- **AI Setup Defaults & Custom Provider**: Updated Gemini default to `gemini-2.5-flash` (Anthropic to `claude-sonnet-4-5`), set **Mistral** as the EU-hosted cloud default without a non-EU warning, and added a `custom` provider option supporting arbitrary LiteLLM / OpenAI-compatible model IDs and optional `api_base` URLs.
- **Metadata Alignment**: Synchronized version `2.0.0` across `pyproject.toml`, `src/bfxpm/__init__.py`, `conda/meta.yaml`, and `CITATION.cff`, and fixed repository URLs in `README.md` and `mkdocs.yml`.

### Fixed
- **`bfxpm organize`**: Added routing for double extensions (`.fastq.gz`, `.fq.gz`, `.fasta.gz`, `.fa.gz`, `.vcf.gz`, `.tar.gz`, `Makefile`, `Procfile`) with single-suffix fallback.
- **`bfxpm ai blueprint generate`**: Fixed `AttributeError` by calling `AIClient.generate_response(...)`.
- **`bfxpm bump`**: Stage only files that exist and were updated so `bump` works in any repository.
- **`bfxpm notebook sync`**: Preserve Material for MkDocs `!!python/name:` YAML tags safely without executing Python code.
- **`bfxpm clean empty`**: Check relative path parts so projects under hidden parent directories clean properly.
- **`bfxpm init --with-git --github-user`**: Preserve the BfxPM attribution link in `README.md`.
- **`bfxpm update` & `bfxpm tree`**: Exit non-zero on `pip` failure and avoid leaking `LESS=""` when unset.

### Security
- Wired `SafetyLayer` into `BioAssistant` tools (`safe_remove_path`) and disabled unguarded `CodeAgent` base tools (`add_base_tools=False`).
- Hardened secret scanner: mask matched secrets inside `--json` `"snippet"` output, emit valid unwrapped JSON, scan staged Git index blobs directly, fail closed on invalid Git repositories, and honor explicit `path`.
- Enforced project-root containment (`is_relative_to`) in `bfxpm map --rollback` and `bfxpm checksum verify`, and skipped ambiguous duplicate basenames during rollback.
- Added secret screening, blocked-file exclusion, and resolved-path self-zip protection to `bfxpm deposit prepare`.
- Validated SRA accessions (`[SED]RR\d+`), rejected `-`-prefixed `--remote` values, and added `--` option terminators for `fastq-dump` and `rsync`.
- Restricted `.bfxpm/ai_config.yaml` permissions to `0o600`, HTML-escaped `bfxpm projects --html`, scrubbed hardcoded credentials in `src/bfxpm/assets/git-essentials/rsconnect.md`, and updated `SECURITY.md`.

### Removed
- Removed unused `bfxpm login` and `bfxpm logout` commands and their plaintext `~/.bfxpm_credentials` file.

## [1.0.1] - 2026-04-23

### Changed
- **Metadata Alignment**: Synchronized the package version `1.0.1` consistently across `pyproject.toml`, `src/bfxpm/__init__.py`, and `conda/meta.yaml`.
- **Conda Recipe**: Fixed YAML escaping/quoting syntax for the project summary definition in `conda/meta.yaml`.

## [1.0.0] - 2026-04-23

### Added
- **Interactive Scaffolding & Command Center**:
  - Built-in `init` command to bootstrap gold-standard, FAIR-compliant project structures with license, metadata, and gitignore.
  - Built-in `organize` tool to classify and route raw biological data, results, reports, scripts, and logs.
  - Multi-command ecosystem including `tree`, `projects`, `compress`, `save`, `history`, `sync`, `login`, `logout`, `run_history`, `show`, `report`, `update`, `modify`, and `map`.
- **Specialized Bioinformatics Tools**:
  - `clean`: Manage and reclaim disk space from large, temporary bioinformatics files.
  - `env`: Orchestrate standard bioinformatics stacks and environment profiles.
  - `pipeline`: Bootstrap Snakemake or Nextflow workflows instantly.
  - `fetch`: Retrieve and route dataset files directly from major external biological repositories.
  - `checksum`: Protect massive datasets from silent bit-rot with full automated manifest management.
  - `flow`: Trace and record interactive terminal sessions into clean, reproducible scripts.
  - `deposit`: Compile and package metadata packages for seamless deposition into FigShare, Dryad, or Zenodo.
- **Agentic AI BioAssistant Integration**:
  - Powered by Hugging Face `smolagents` and the `google-genai` SDK.
  - Provides a project-aware chatbot (`bfxpm ai chat`) which understands the active project structure and files.
  - Displays transparent real-time "Internal Thoughts" reasoning chains.
  - Support for local LLMs via `Ollama` and remote models via `google-genai`.
- **Intelligent Safety Layer**:
  - Safety interceptor that detects potentially destructive operations (e.g., `rm`).
  - Automated timestamped backups of target paths within `.bfxpm/backups/`.
  - Rich-rendered interactive confirmation prompts.
- **Testing & Quality Assurance**:
  - Robust `pytest` harness testing CLI initialization, outside-in vacuums, scans, and summary report generations.
