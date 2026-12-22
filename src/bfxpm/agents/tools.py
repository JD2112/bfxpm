import os
import shutil
from pathlib import Path
from bfxpm.utils import get_project_dir


def create_bio_tools(safety=None):
    """Build smolagents tools lazily so core bfxpm stays free of AI dependencies."""
    try:
        from smolagents import tool
    except ImportError as e:
        raise RuntimeError(
            'Missing AI dependency. Install optional AI extras with: pip install "bfxpm[ai]"'
        ) from e

    @tool
    def list_project_files(recursive: bool = False) -> str:
        """
        Lists the files in the current bioinformatics project.
        Args:
            recursive: Whether to list files recursively.
        """
        root = get_project_dir()
        result = []
        if recursive:
            for r, _, f in os.walk(root):
                if any(x in r for x in [".git", ".venv", ".bfxpm"]):
                    continue
                for file in f:
                    result.append(os.path.join(r, file))
        else:
            result = [f for f in os.listdir(root) if os.path.isfile(os.path.join(root, f))]

        return "\n".join(result[:100]) or "No files found."

    @tool
    def read_metadata() -> str:
        """
        Reads the bioinformatics project metadata from project_tracker.yaml or pyproject.toml.
        """
        root = get_project_dir()
        for mf in ["project_tracker.yaml", "pyproject.toml", "project.yml"]:
            path = root / mf
            if path.exists():
                with open(path, "r") as f:
                    return f"Content of {mf}:\n{f.read()}"
        return "No metadata file found."

    @tool
    def get_bfxpm_manual() -> str:
        """
        Returns a summary of available BfxPM commands and their purposes.
        """
        return """
        Available commands:
        - init: Initialize project
        - scan: Scan for files
        - organize: Route files to correct folders
        - clean: Manage disk space
        - checksum: Data integrity
        - flow: Record sessions
        - sync: Backup data
        - report: Project status
        """

    @tool
    def safe_remove_path(rel_path: str) -> str:
        """
        Safely delete a file or directory inside the project after user confirmation and backup.
        Args:
            rel_path: Path relative to the project root to remove.
        """
        root = get_project_dir().resolve()
        target = (root / rel_path).resolve()
        if not target.is_relative_to(root) or target == root:
            return f"Refused: '{rel_path}' is outside the project root."
        if not target.exists():
            return f"Not found: '{rel_path}'."
        if safety is None:
            return "Refused: safety layer is not configured."
        if not safety.confirm_destructive_action(f"Delete {rel_path}", [target]):
            return f"Cancelled deletion of '{rel_path}'."
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        return f"Deleted '{rel_path}'."

    return [list_project_files, read_metadata, get_bfxpm_manual, safe_remove_path]
