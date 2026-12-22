# BfxPM: Bioinformatician's Project Manager

<p align="center">
  <img src="https://raw.githubusercontent.com/JD2112/bfxpm/main/assets/bfxpm_logo.png" width="300" alt="BfxPM Logo">
</p>

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/release/python-3100/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Conda](https://img.shields.io/badge/install%20with-conda-green.svg)](https://anaconda.org/bioconda/bfxpm)
[![Standards: FAIR](https://img.shields.io/badge/Standards-FAIR-orange.svg)](https://www.nature.com/articles/sdata201618)
[![DOI](https://zenodo.org/badge/1218729858.svg)](https://doi.org/10.5281/zenodo.19714258)

**BfxPM** is a professional-grade CLI ecosystem designed for the high-throughput, data-heavy workflows of modern computational biology. It transforms messy research directories into standardized, FAIR-compliant project structures, while providing an Agentic AI layer to assist with complex bioinformatic tasks.

## Key Features

### Professional Scaffolding

- **FAIR Compliance**: Instantly scaffold projects with `CONTRIBUTING.md`, `CITATION.cff`, `LICENSE`, and standard GitHub Action workflows.
- **MkDocs Ready**: One-command generation of a complete documentation suite (`docs/`, `mkdocs.yml`).
- **Scientific Attribution**: Auto-populates metadata with your ORCID ID and project specifics.

### Intelligent Organization, Mapping & Versioning

<p align="center">
  <img src="assets/bfxpm_organize_demo.gif" width="700" alt="BfxPM Organize Demo">
</p>

- **`bfxpm organize`**: A specialized detection engine that routes sequences, alignments, compressed formats (`.fastq.gz`, `.vcf.gz`, `.tar.gz`), and reports (PDF/HTML) into dedicated subfolders (`results/reports` vs `results/figures`).
- **Outside-In Vacuum**: Run organization from a parent folder to "vacuum" messy files into your project structure.
- **`bfxpm map --rollback`**: Take immutable snapshots of your project state and revert instantly.
- **`bfxpm save` (Conventional Commits)**: Commitizen-style interactive prompter ensuring standardized conventional commit messages.
- **`bfxpm bump` (Automated Releases)**: Automatically determines semver version increments from Conventional Commit history, bumps package versions (`pyproject.toml`, `conda/meta.yaml`, `__init__.py`), updates `CHANGELOG.md`, and tags the new release in one command.

### Bioinformatics Toolset

- **`bfxpm env`**: Standardized environment management for common bioinformatic stacks.
- **`bfxpm pipeline`**: Scaffold analysis pipelines specifically for **Nextflow** and **Snakemake**.
- **`bfxpm fetch`**: Intelligent data retrieval and routing from external biological repositories.
- **`bfxpm tree`**: A high-performance scientific tree viewer with pager support and hidden file toggles.

### Data Integrity & Publication

- **`bfxpm checksum`**: Full manifest management to detect bit-rot in massive datasets.
- **`bfxpm flow`**: Record interactive terminal sessions into reproducible shell scripts.
- **`bfxpm deposit`**: One-command preparation for deposition to Zenodo, FigShare, and Dryad (with secret screening and blocked-file exclusion).

### Lab Notebook & Security

- **`bfxpm notebook`**: Automated Electronic Lab Notebook (`new`, `capture`, `convert` to Quarto `.qmd`, `sync` to MkDocs) capturing Git commit hash, active environment, system info, and SHA-256 checksums of modified files.
- **`bfxpm security`**: Built-in secret and credential scanner (`scan`, `hook`, `--staged --ci`, `--json`) with pre-commit and GitHub Actions integration.

## Agentic AI Integration

BfxPM includes an optional **BioAssistant** (`pip install "bfxpm[ai]"`) powered by [SmolAgents](https://github.com/huggingface/smolagents), supporting local **Ollama** models, EU-hosted **Mistral** (EU cloud default), **Google Gemini** (`google-genai`, default `gemini-2.5-flash`), OpenAI, Anthropic, Groq, and **custom** LiteLLM / OpenAI-compatible API models.

- **`bfxpm ai chat`**: Interactive, project-aware assistant that understands your directory structure and metadata.
- **`bfxpm ai blueprint`**: 15-stage AI specification template suite (`list`, `init`, `prompt`, `generate`).
- **Safety Layer**: Restricts agent deletion to `SafetyLayer`-backed tools (`safe_remove_path`) with project-root bounds checking, confirmation prompts, and timestamped backups in `.bfxpm/backups/` (unguarded base tools disabled).
- **Local & Cloud Flexibility**: Configure via `bfxpm ai setup` to use local (Ollama), EU cloud (Mistral), major cloud providers, or any custom API endpoint/model (API keys stored with owner-only `0o600` permissions).

## Installation

### Prerequisites

- Python 3.10+ (3.13 recommended)
- Conda (Optional, for `bfxpm env` features)

### via Pip

```bash
pip install bfxpm              # Core CLI (lightweight: typer, rich, pyyaml, GitPython)
pip install "bfxpm[ai]"        # Optional Agentic AI assistant (smolagents, ollama, google-genai, litellm)
pip install "bfxpm[docs]"      # Optional MkDocs Material documentation support
pip install "bfxpm[all]"       # Core + AI + Docs
```

### via Conda

```bash
conda install jd2112::bfxpm
```

---

## Quick Start

> **Starting BfxPM**
> Start using `bfxpm` or `bfxpm --help` to see all the available commands.

**1. Initialize a "Gold Standard" project:**

```bash
bfxpm init
```

**2. Interact with your BioAssistant:**

```bash
bfxpm ai setup  # Configure your API keys
bfxpm ai chat   # "How should I structure my differential expression analysis?"
```

**3. Clean up the "Mess":**

```bash
bfxpm organize  # Automatically routes files and asks about unknown folders
```

**4. Visualize & Document:**

```bash
bfxpm tree --all              # View all files including hidden .git/
bfxpm notebook new "Initial QC"
bfxpm security scan           # Check for accidentally exposed secrets
bfxpm report                  # Generate a comprehensive project status report
```

---

## Architecture & Development

### Project Structure

BfxPM follows a modular, production-grade architecture:

- `src/bfxpm/agents/`: Optional AI agent logic and `SafetyLayer`-backed tools.
- `src/bfxpm/commands/`: Individual CLI command modules.
- `src/bfxpm/security.py`: Secret scanning, staged Git-index inspection, and pre-commit hook installer.
- `tests/`: Automated `pytest` suite (55 tests).

### Developer Environment

To set up for contributions:

```bash
git clone https://github.com/JD2112/bfxpm.git
cd bfxpm
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

---

## License & Attribution

Licensed under the **MIT License**. See [LICENSE](LICENSE) for details.
Developed and maintained by **Jyotirmoy Das**.


## Citations

Jyotirmoy Das. (2026). JD2112/bfxpm: Bioinformatician's Project Manager (v1.0.1). Zenodo. https://doi.org/10.5281/zenodo.19714271

---

## Developer's Notes

- **Python 3.10+ (Tested through 3.13)**: Core CLI is verified across Python 3.10–3.13 on Linux and macOS in GitHub Actions CI.
- **Lightweight Core**: AI (`google-genai`, `smolagents`, `ollama`, `litellm`) and documentation (`mkdocs-material`) dependencies are optional extras (`bfxpm[ai]`, `bfxpm[docs]`, `bfxpm[all]`).
- **Safety First**: Repository secret scanning, `THREAT-MODEL.md`, bounds-checked file operations, and `SafetyLayer`-backed AI tools protect research data and credentials.

---

_Developed with ❤️ for Bioinformaticians by a Bioinformatician_
