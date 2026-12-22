import typer
import yaml
import json
import re
import os
import hashlib
import platform
import multiprocessing
import subprocess
from datetime import datetime
from pathlib import Path
from rich.table import Table
from rich.panel import Panel
from bfxpm.utils import console, get_project_dir, smart_confirm, smart_prompt, CONTEXT_SETTINGS

notebook_app = typer.Typer(help="Manage and document bioinformatics lab notebooks", rich_markup_mode="rich", context_settings=CONTEXT_SETTINGS)


class _YamlTag:
    """Opaque wrapper to round-trip unknown YAML tags (e.g. !!python/name:...) safely."""

    def __init__(self, tag: str, value):
        self.tag = tag
        self.value = value


class _MkDocsLoader(yaml.SafeLoader):
    pass


class _MkDocsDumper(yaml.SafeDumper):
    pass


def _make_unknown_tag_constructor(prefix: str):
    def _construct(loader, tag_suffix, node):
        full_tag = f"{prefix}{tag_suffix}"
        if isinstance(node, yaml.ScalarNode):
            val = loader.construct_scalar(node)
        elif isinstance(node, yaml.SequenceNode):
            val = loader.construct_sequence(node, deep=True)
        elif isinstance(node, yaml.MappingNode):
            val = loader.construct_mapping(node, deep=True)
        else:
            val = None
        return _YamlTag(full_tag, val)
    return _construct


def _represent_yaml_tag(dumper, data: _YamlTag):
    if isinstance(data.value, list):
        return dumper.represent_sequence(data.tag, data.value)
    if isinstance(data.value, dict):
        return dumper.represent_mapping(data.tag, data.value)
    return dumper.represent_scalar(data.tag, str(data.value))


_MkDocsLoader.add_multi_constructor("tag:yaml.org,2002:python/", _make_unknown_tag_constructor("tag:yaml.org,2002:python/"))
_MkDocsLoader.add_multi_constructor("!", _make_unknown_tag_constructor("!"))
_MkDocsDumper.add_representer(_YamlTag, _represent_yaml_tag)

def slugify(text: str) -> str:
    """Convert text to a safe filename slug using underscores."""
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[-\s]+", "_", text)
    return text.strip("_")

def get_system_info():
    """Retrieve OS, CPU cores, and RAM size in a cross-platform manner without external dependencies."""
    os_name = platform.system()
    cpu_cores = multiprocessing.cpu_count()
    ram_gb = "N/A"
    
    if os_name == "Darwin":
        try:
            mem_bytes = subprocess.check_output(["sysctl", "-n", "hw.memsize"]).strip()
            ram_gb = f"{round(int(mem_bytes) / (1024**3), 1)} GB"
        except Exception:
            pass
    elif os_name == "Linux":
        try:
            with open("/proc/meminfo", "r") as f:
                for line in f:
                    if line.startswith("MemTotal:"):
                        mem_kb = int(line.split()[1])
                        ram_gb = f"{round(mem_kb / (1024**2), 1)} GB"
                        break
        except Exception:
            pass
    elif os_name == "Windows":
        try:
            out = subprocess.check_output(["wmic", "ComputerSystem", "get", "TotalPhysicalMemory"]).decode()
            lines = [l.strip() for l in out.splitlines() if l.strip()]
            if len(lines) > 1:
                mem_bytes = int(lines[1])
                ram_gb = f"{round(mem_bytes / (1024**3), 1)} GB"
        except Exception:
            pass
            
    return f"{os_name}, {cpu_cores} Cores, {ram_gb} RAM"

def get_git_hash(project_dir: Path) -> str:
    """Retrieve the current Git commit hash if in a Git repository."""
    try:
        import git
        repo = git.Repo(project_dir, search_parent_directories=True)
        return repo.head.object.hexsha[:8]
    except Exception:
        return "N/A"

def get_available_templates(project_dir: Path = None) -> list:
    """Get list of available templates from packaged defaults and local project templates."""
    templates = []
    
    # 1. Package defaults
    pkg_dir = Path(__file__).parent.parent / "assets" / "notebook-templates"
    if pkg_dir.exists():
        for p in pkg_dir.glob("*.md"):
            templates.append({
                "name": p.stem,
                "type": "default",
                "path": p
            })
            
    # 2. Local project templates
    if project_dir:
        local_dir = project_dir / "notebooks" / "templates"
        if local_dir.exists():
            for p in local_dir.glob("*.md"):
                templates.append({
                    "name": p.stem,
                    "type": "local",
                    "path": p
                })
                
    # Deduplicate keeping local if same name
    seen = {}
    for t in templates:
        name = t["name"]
        if name not in seen or t["type"] == "local":
            seen[name] = t
            
    return sorted(list(seen.values()), key=lambda x: x["name"])

TOPIC_KEYWORDS = {
    "rnaseq": ["deseq2", "edger", "limma", "star", "salmon", "tximport", "featurecounts", "readcounts", "deg"],
    "transcriptome": ["deseq2", "edger", "limma", "star", "salmon", "tximport", "featurecounts", "readcounts", "deg"],
    "methylation_arrays": ["minfi", "limma", "preprocessfunnorm", "swan", "detp", "dmrcate", "bumphunter", "methylepic", "epicarray"],
    "wgbs": ["bismark", "methylkit", "trimgalore", "bwa-meth", "dss", "cpg"],
    "rrbs": ["bismark", "methylkit", "trimgalore", "bwa-meth", "dss", "cpg", "mspi"],
    "emseq": ["bwa-meth", "picard", "enzymatic", "conversion", "cpg"],
    "exome": ["gatk", "haplotypecaller", "mutect2", "bwa-mem", "picard", "samtools", "freebayes", "vep", "annovar"],
    "whole_genome": ["gatk", "haplotypecaller", "mutect2", "bwa-mem", "picard", "samtools", "manta", "cnvkit"],
    "chipseq": ["macs2", "macs3", "chipseeker", "diffbind", "bowtie2", "deeptools", "peakcalling"]
}

def get_ai_script_summary(project_dir: Path, script_path: Path, content: str, topic: str) -> str:
    """Try to use the project's configured AI agent to extract analysis steps/highlights from a script."""
    try:
        from bfxpm.ai_config import AIConfig
        from bfxpm.ai_client import AIClient
        config = AIConfig()
        client = AIClient(config)
        if client.test_connection():
            messages = [
                {
                    "role": "user",
                    "content": f"You are a bioinformatics assistant. Inspect the following script from a project. "
                               f"Topic: {topic}. Path: {script_path}.\n"
                               f"Content:\n{content[:8000]}\n\n"
                               f"Determine if this script relates to the topic. If yes, write a concise markdown summary (3-5 lines) outlining what it does, its main steps, and its key functions/tools. If not related, reply with exactly 'NOT RELATED'."
                }
            ]
            res = client.generate_response(messages).strip()
            if "NOT RELATED" in res:
                return ""
            return f"### Script: `{script_path.relative_to(project_dir)}`\n\n{res}\n"
    except Exception:
        pass
    return ""

def fallback_script_scan(project_dir: Path, script_path: Path, content: str, topic: str) -> str:
    """Scan file content using keyword heuristics to determine if it is relevant to the topic."""
    topic_clean = topic.lower().replace("-", "").replace("_", "")
    keywords = []
    for k, v in TOPIC_KEYWORDS.items():
        if k in topic_clean or topic_clean in k:
            keywords.extend(v)
            
    content_lower = content.lower()
    matched = False
    for kw in keywords:
        if kw in content_lower:
            matched = True
            break
            
    if not matched:
        return ""
        
    lines = content.splitlines()
    summary = []
    
    summary.append(f"### Script Reference: `{script_path.relative_to(project_dir)}` (Matched via keyword heuristics)")
    summary.append(f"- **Potential Tools/Keywords Matched**: " + ", ".join([kw for kw in keywords if kw in content_lower]))
    
    # Extract functions
    funcs = []
    for line in lines[:150]:
        if line.strip().startswith("def ") or "function(" in line or line.strip().startswith("process ") or line.strip().startswith("workflow "):
            funcs.append(line.strip())
            
    if funcs:
        summary.append("- **Key Functions / Steps Defined**:")
        for f in funcs[:5]:
            summary.append(f"  - `{f}`")
            
    # Include first 5 non-comment lines
    code_snippet = []
    for line in lines[:30]:
        if line.strip() and not line.strip().startswith("#") and not line.strip().startswith("//"):
            code_snippet.append(line)
            if len(code_snippet) == 5:
                break
                
    if code_snippet:
        summary.append("- **Script Snippet Outline**:")
        summary.append("  ```" + (script_path.suffix.strip(".") or "txt"))
        for cs in code_snippet:
            summary.append("  " + cs)
        summary.append("  ```")
        
    return "\n".join(summary) + "\n"

def scan_local_scripts(project_dir: Path, topic: str) -> str:
    """Recursively scans scripts/ for files related to the topic."""
    scripts_dir = project_dir / "scripts"
    if not scripts_dir.exists():
        return ""
        
    matched_summaries = []
    extensions = {".py", ".r", ".sh", ".nf", ".smk", ".qmd", ".rmd"}
    
    for root, dirs, files in os.walk(scripts_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for file in files:
            path = Path(root) / file
            if path.suffix.lower() in extensions:
                try:
                    with open(path, "r", errors="ignore") as f:
                        content = f.read(15000)
                    if not content.strip():
                        continue
                        
                    # Try AI first
                    summary = get_ai_script_summary(project_dir, path, content, topic)
                    if not summary:
                        # Fallback to keyword matching
                        summary = fallback_script_scan(project_dir, path, content, topic)
                        
                    if summary:
                        matched_summaries.append(summary)
                except Exception:
                    pass
                    
    if matched_summaries:
        return "\n".join(matched_summaries)
    return ""

def update_central_metadata(project_dir: Path, note_path: Path, entry_metadata: dict):
    """Update the centralized metadata.json with the new/updated entry."""
    meta_json_path = project_dir / "notebooks" / "metadata.json"
    data = []
    
    if meta_json_path.exists():
        try:
            with open(meta_json_path, "r") as f:
                data = json.load(f)
                if not isinstance(data, list):
                    data = []
        except Exception:
            data = []
            
    # Find if note already exists in index and update, or append
    rel_path = str(note_path.relative_to(project_dir))
    entry_metadata["filepath"] = rel_path
    
    updated = False
    for i, item in enumerate(data):
        if item.get("filepath") == rel_path:
            data[i] = entry_metadata
            updated = True
            break
            
    if not updated:
        data.append(entry_metadata)
        
    # Sort entries by date descending
    data.sort(key=lambda x: x.get("date", ""), reverse=True)
    
    with open(meta_json_path, "w") as f:
        json.dump(data, f, indent=4)

@notebook_app.command("new")

def new_entry(
    title: str = typer.Argument(..., help="Title of the new lab notebook entry"),
    template: str = typer.Option("daily", "--template", "-t", help="Template to use (e.g., daily, rnaseq, wgbs)")
):
    """
    Create a new lab notebook entry with automated metadata capturing.
    """
    project_dir = get_project_dir()
    notebooks_dir = project_dir / "notebooks"
    notebooks_dir.mkdir(parents=True, exist_ok=True)
    
    # Read project.yml
    author = "Unknown"
    project_name = project_dir.name
    project_yml_path = project_dir / "project.yml"
    if project_yml_path.exists():
        try:
            with open(project_yml_path, "r") as f:
                p_meta = yaml.safe_load(f) or {}
                author = p_meta.get("author", "Unknown")
                project_name = p_meta.get("project_name", project_dir.name)
        except Exception:
            pass
            
    today_str = datetime.now().strftime("%Y-%m-%d")
    slug = slugify(title)
    filename = f"{today_str}_{slug}"
    
    md_path = notebooks_dir / f"{filename}.md"
    json_path = notebooks_dir / f"{filename}.json"
    
    if md_path.exists():
        if not smart_confirm(f"Entry '{filename}.md' already exists. Overwrite?"):
            console.print("[yellow]Aborted.[/yellow]")
            return
            
    # Load Template (check local first, then default)
    local_template_file = notebooks_dir / "templates" / f"{template}.md"
    templates_dir = Path(__file__).parent.parent / "assets" / "notebook-templates"
    pkg_template_file = templates_dir / f"{template}.md"
    
    template_file = None
    if local_template_file.exists():
        template_file = local_template_file
    elif pkg_template_file.exists():
        template_file = pkg_template_file
        
    if not template_file:
        available = [t["name"] for t in get_available_templates(project_dir)]
        console.print(f"[bold red]Template '{template}' not found.[/bold red]")
        console.print(f"Available templates: {', '.join(available)}")
        # Fallback to daily
        if (notebooks_dir / "templates" / "daily.md").exists():
            template_file = notebooks_dir / "templates" / "daily.md"
        else:
            template_file = templates_dir / "daily.md"
            
        if not template_file.exists():
            body_content = "# Log: {title}\n\n## Notes\n-"
        else:
            console.print("[yellow]Falling back to 'daily' template.[/yellow]")
            body_content = template_file.read_text()
    else:
        body_content = template_file.read_text()
        
    body_content = body_content.replace("{title}", title)
    
    # Scan local scripts for matches
    script_summary = scan_local_scripts(project_dir, template)
    if script_summary:
        body_content = body_content.replace(
            "<!-- INSERT_SCRIPTS_HERE -->\n- No local matching scripts detected yet. Run `bfxpm notebook capture` or add script reference.",
            script_summary
        )
        body_content = body_content.replace(
            "<!-- INSERT_SCRIPTS_HERE -->\n- No local matching scripts detected yet.",
            script_summary
        )


    
    # Capture Metadata
    git_hash = get_git_hash(project_dir)
    conda_env = os.environ.get("CONDA_DEFAULT_ENV") or os.environ.get("PIXI_ENVIRONMENT") or "N/A"
    sys_info = get_system_info()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    front_matter = {
        "title": title,
        "date": timestamp,
        "author": author,
        "project": project_name,
        "git_commit": git_hash,
        "env_active": conda_env,
        "system": sys_info,
        "data_inputs": [],
        "tags": [template]
    }
    
    # Write MD File with YAML Front Matter
    yaml_str = yaml.dump(front_matter, sort_keys=False).strip()
    full_md_content = f"---\n{yaml_str}\n---\n\n{body_content}"
    
    with open(md_path, "w") as f:
        f.write(full_md_content)
        
    # Write JSON Sidecar
    with open(json_path, "w") as f:
        json.dump(front_matter, f, indent=4)
        
    # Update central metadata index
    update_central_metadata(project_dir, md_path, front_matter)
    
    console.print(f"[bold green]✔[/bold green] Created Markdown notebook entry: [cyan]{md_path.relative_to(project_dir)}[/cyan]")
    console.print(f"[bold green]✔[/bold green] Created JSON sidecar metadata: [cyan]{json_path.relative_to(project_dir)}[/cyan]")

@notebook_app.command("capture")
def capture(
    file_path: str = typer.Option(None, "--file", "-f", help="Specify a notebook Markdown entry to update. Defaults to the latest entry.")
):
    """
    Scan project for modified files and auto-update the target lab notebook entry with metadata and checksums.
    """
    project_dir = get_project_dir()
    notebooks_dir = project_dir / "notebooks"
    
    if not notebooks_dir.exists():
        console.print("[bold red]No 'notebooks/' directory found. Run 'bfxpm notebook new' first.[/bold red]")
        return
        
    target_md = None
    if file_path:
        target_md = Path(file_path).resolve()
    else:
        # Find the latest .md file in notebooks/
        md_files = sorted(list(notebooks_dir.glob("*.md")), key=os.path.getmtime, reverse=True)
        if md_files:
            target_md = md_files[0]
            
    if not target_md or not target_md.exists():
        console.print("[bold red]No target notebook entry file found.[/bold red]")
        return
        
    console.print(f"[yellow]Scanning files and updating notebook entry: [bold]{target_md.name}[/bold][/yellow]")
    
    # Excluded directories
    excluded_dirs = {".git", ".bfxpm", ".venv", ".pytest_cache", "intermediate", "scratch", "notebooks", "node_modules", "dist"}
    
    modified_files = []
    now = datetime.now()
    
    # Scan project files modified in last 24 hours
    for root, dirs, files in os.walk(project_dir):
        # Filter directories in place
        dirs[:] = [d for d in dirs if d not in excluded_dirs and not d.startswith(".")]
        
        for file in files:
            if file.startswith("."):
                continue
            path = Path(root) / file
            # Check modification time
            try:
                mtime = datetime.fromtimestamp(path.stat().st_mtime)
                diff = now - mtime
                if diff.total_seconds() <= 86400: # 24 hours
                    # Generate SHA256 for data files and larger files
                    sha256 = ""
                    # If size is reasonable (< 50MB), we calculate checksum for provenance
                    if path.stat().st_size < 50 * 1024 * 1024:
                        hasher = hashlib.sha256()
                        with open(path, "rb") as f:
                            for chunk in iter(lambda: f.read(65536), b""):
                                hasher.update(chunk)
                        sha256 = hasher.hexdigest()
                    
                    modified_files.append({
                        "path": str(path.relative_to(project_dir)),
                        "sha256": sha256,
                        "modified_at": mtime.strftime("%Y-%m-%d %H:%M:%S")
                    })
            except Exception:
                pass
                
    if not modified_files:
        console.print("[yellow]No modified files detected in the last 24 hours.[/yellow]")
        return
        
    # Read current Markdown content and parse front matter
    content = target_md.read_text()
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n(.*)$", content, re.DOTALL)
    
    if not match:
        console.print("[bold red]Failed to parse front matter of the Markdown file.[/bold red]")
        return
        
    front_matter_str = match.group(1)
    body_text = match.group(2)
    
    try:
        front_matter = yaml.safe_load(front_matter_str) or {}
    except Exception as e:
        console.print(f"[bold red]Failed to load front matter YAML: {e}[/bold red]")
        return
        
    # Merge / update modified files
    existing_inputs = front_matter.get("data_inputs", [])
    if not isinstance(existing_inputs, list):
        existing_inputs = []
        
    existing_paths = {item.get("path") for item in existing_inputs if isinstance(item, dict)}
    
    added_count = 0
    for mf in modified_files:
        if mf["path"] not in existing_paths:
            existing_inputs.append(mf)
            added_count += 1
            
    front_matter["data_inputs"] = existing_inputs
    
    # Write back updated Markdown
    yaml_str = yaml.dump(front_matter, sort_keys=False).strip()
    updated_md_content = f"---\n{yaml_str}\n---\n\n{body_text}"
    with open(target_md, "w") as f:
        f.write(updated_md_content)
        
    # Write back matching JSON
    json_path = target_md.with_suffix(".json")
    with open(json_path, "w") as f:
        json.dump(front_matter, f, indent=4)
        
    # Update central index
    update_central_metadata(project_dir, target_md, front_matter)
    
    # Display results
    table = Table(title="Captured Modified Files")
    table.add_column("File Path", style="cyan")
    table.add_column("SHA-256 Checksum", style="green", overflow="fold")
    table.add_column("Modified Time", style="yellow")
    
    for f in modified_files:
        table.add_row(f["path"], f["sha256"] or "Skipped (too large)", f["modified_at"])
        
    console.print(table)
    console.print(f"[bold green]✔ Added {added_count} new captured file(s) to '{target_md.name}'.[/bold green]")

@notebook_app.command("convert")
def convert_to_qmd(
    file_path: str = typer.Argument(..., help="Path to the Markdown notebook entry to convert to Quarto (.qmd)")
):
    """
    Convert a Markdown lab notebook entry to Quarto (.qmd) format.
    """
    md_path = Path(file_path).resolve()
    if not md_path.exists() or md_path.suffix != ".md":
        console.print(f"[bold red]Markdown file not found at '{file_path}'.[/bold red]")
        return
        
    qmd_path = md_path.with_suffix(".qmd")
    
    # Read Markdown
    content = md_path.read_text()
    
    # Quarto files natively support YAML front matter, so a simple copy with potential
    # Quarto-specific formatting adjustments is sufficient. Let's make sure it's valid.
    with open(qmd_path, "w") as f:
        f.write(content)
        
    console.print(f"[bold green]✔ Converted '{md_path.name}' to Quarto format: [cyan]{qmd_path.name}[/cyan][/bold green]")

@notebook_app.command("sync")
def sync_notebooks():
    """
    Sync all lab notebooks into MkDocs documentation if enabled.
    """
    project_dir = get_project_dir()
    notebooks_dir = project_dir / "notebooks"
    mkdocs_file = project_dir / "mkdocs.yml"
    
    if not notebooks_dir.exists():
        console.print("[bold red]No 'notebooks/' directory found.[/bold red]")
        return
        
    if not mkdocs_file.exists():
        console.print("[bold yellow]MkDocs is not enabled in this project (mkdocs.yml not found).[/bold yellow]")
        return
        
    docs_notebooks_dir = project_dir / "docs" / "notebooks"
    docs_notebooks_dir.mkdir(parents=True, exist_ok=True)
    
    import shutil
    
    md_files = sorted(list(notebooks_dir.glob("*.md")))
    if not md_files:
        console.print("[yellow]No notebook entries to sync.[/yellow]")
        return
        
    # Copy markdown files to docs/notebooks/
    synced_files = []
    for md in md_files:
        dest = docs_notebooks_dir / md.name
        shutil.copy(md, dest)
        synced_files.append(f"docs/notebooks/{md.name}")
        
    # Update mkdocs.yml navigation
    try:
        with open(mkdocs_file, "r") as f:
            mkdocs_config = yaml.load(f, Loader=_MkDocsLoader) or {}
            
        if "nav" in mkdocs_config:
            nav = mkdocs_config["nav"]
            
            # Find or create "Lab Notebook" section
            notebook_section = None
            section_idx = -1
            
            for i, item in enumerate(nav):
                if isinstance(item, dict) and "Lab Notebook" in item:
                    notebook_section = item["Lab Notebook"]
                    section_idx = i
                    break
                    
            new_section_pages = []
            for sf in synced_files:
                # E.g. "2026-06-22 RNA-Seq differential expression"
                filename_clean = Path(sf).stem.replace("_", " ").title()
                # Remove date from title for display if desired, or keep it
                new_section_pages.append({filename_clean: f"notebooks/{Path(sf).name}"})
                
            if notebook_section is not None:
                nav[section_idx] = {"Lab Notebook": new_section_pages}
            else:
                nav.append({"Lab Notebook": new_section_pages})
                
            mkdocs_config["nav"] = nav
            
            with open(mkdocs_file, "w") as f:
                yaml.dump(mkdocs_config, f, Dumper=_MkDocsDumper, sort_keys=False)
                
            console.print("[bold green]✔ Updated mkdocs.yml navigation with synced notebook entries.[/bold green]")
    except Exception as e:
        console.print(f"[bold red]Failed to update mkdocs.yml nav: {e}[/bold red]")
        
    console.print(f"[bold green]✔ Successfully synced {len(md_files)} notebook(s) to docs/notebooks/.[/bold green]")

@notebook_app.command("list")
def list_entries():
    """
    List all lab notebook entries in the project.
    """
    project_dir = get_project_dir()
    meta_json_path = project_dir / "notebooks" / "metadata.json"
    
    if not meta_json_path.exists():
        console.print("[yellow]No notebook entries indexed. Run 'bfxpm notebook new' to create one.[/yellow]")
        return
        
    try:
        with open(meta_json_path, "r") as f:
            entries = json.load(f)
    except Exception as e:
        console.print(f"[bold red]Failed to read notebook index: {e}[/bold red]")
        return
        
    if not entries:
        console.print("[yellow]No notebook entries found.[/yellow]")
        return
        
    table = Table(title="Bioinformatics Lab Notebook Entries")
    table.add_column("Date", style="green")
    table.add_column("Title", style="cyan bold")
    table.add_column("Assay / Tag", style="magenta")
    table.add_column("Git Commit", style="yellow")
    table.add_column("Captured Files", justify="right")
    
    for entry in entries:
        inputs_count = len(entry.get("data_inputs", []))
        tags_str = ", ".join(entry.get("tags", []))
        table.add_row(
            entry.get("date", "N/A"),
            entry.get("title", "N/A"),
            tags_str,
            entry.get("git_commit", "N/A"),
            str(inputs_count)
        )
        
    console.print(table)


# --- Templates Subcommand Group ---

templates_app = typer.Typer(help="Manage lab notebook templates", rich_markup_mode="rich", context_settings=CONTEXT_SETTINGS)
notebook_app.add_typer(templates_app, name="templates", help="Manage lab notebook templates")

@templates_app.command("list")
def list_templates():
    """
    List all available (default and local) lab notebook templates.
    """
    project_dir = get_project_dir()
    templates = get_available_templates(project_dir)
    
    table = Table(title="Available Notebook Templates")
    table.add_column("Template Name", style="cyan bold")
    table.add_column("Type", style="magenta")
    table.add_column("Source Path", style="dim")
    
    for t in templates:
        type_str = "[green]local[/green]" if t["type"] == "local" else "[blue]default[/blue]"
        # If in project, show relative path, else absolute
        try:
            rel_path = str(t["path"].relative_to(project_dir))
        except ValueError:
            rel_path = str(t["path"])
            
        table.add_row(
            t["name"],
            type_str,
            rel_path
        )
    console.print(table)

@templates_app.command("create")
def create_template(
    name: str = typer.Argument(..., help="Name of the new template to create")
):
    """
    Create a new local lab notebook template under notebooks/templates/.
    """
    project_dir = get_project_dir()
    local_dir = project_dir / "notebooks" / "templates"
    local_dir.mkdir(parents=True, exist_ok=True)
    
    template_path = local_dir / f"{slugify(name)}.md"
    if template_path.exists():
        if not smart_confirm(f"Template '{template_path.name}' already exists. Overwrite?"):
            console.print("[yellow]Aborted.[/yellow]")
            return
            
    skeleton = f"""# Template: {name}

## 🎯 Objective
- Describe the biological or analytical goal.

## 💻 Strategy & Execution
- Software tools, pipeline parameter details, reference resources.

## 📊 Summary of Results
- Log key plots, tables, and quality metrics here.

## 🏁 Discussion & Conclusions
- What do the results mean biologically? What is next?
"""
    with open(template_path, "w") as f:
        f.write(skeleton)
        
    console.print(f"[bold green]✔[/bold green] Created local template at: [cyan]{template_path.relative_to(project_dir)}[/cyan]")
    console.print("[dim]You can now customize this template file and use it with '--template <name>'.[/dim]")

