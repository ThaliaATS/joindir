"""Geração de árvore textual de diretórios, respeitando as regras do Joindir."""
import os
from pathlib import Path

from scanner import load_gitignore_patterns, matches_gitignore
from security import is_sensitive_filename


def render_project_tree(folder: Path, configuration: dict) -> str:
    """Gera uma árvore com todos os tipos de arquivo, exceto itens ignorados."""
    folder = folder.resolve()
    ignored_folders = configuration.get("ignored_folders", set())
    ignored_files = configuration.get("ignored_files", set())
    ignored_suffixes = configuration.get("ignored_suffixes", ())
    gitignore_patterns = load_gitignore_patterns(folder)
    lines = [folder.name or str(folder), ""]

    def visible_entries(directory: Path):
        entries = []
        try:
            with os.scandir(directory) as iterator:
                for entry in iterator:
                    name = entry.name
                    path = Path(entry.path)
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            if name.casefold() in ignored_folders:
                                continue
                            relative = path.relative_to(folder).parts
                            if matches_gitignore(relative, gitignore_patterns):
                                continue
                            entries.append((name.casefold(), name, True))
                        elif entry.is_file(follow_symlinks=False):
                            lower = name.casefold()
                            if is_sensitive_filename(name) or lower in ignored_files:
                                continue
                            if any(lower.endswith(suffix) for suffix in ignored_suffixes):
                                continue
                            if gitignore_patterns and matches_gitignore(
                                path.relative_to(folder).parts, gitignore_patterns
                            ):
                                continue
                            entries.append((name.casefold(), name, False))
                    except OSError:
                        continue
        except OSError:
            return []
        return sorted(entries, key=lambda item: (not item[2], item[0]))

    def walk(directory: Path, prefix: str = ""):
        entries = visible_entries(directory)
        for index, (_sort, name, is_dir) in enumerate(entries):
            is_last = index == len(entries) - 1
            connector = "└── " if is_last else "├── "
            lines.append(f"{prefix}{connector}{name}{'/' if is_dir else ''}")
            if is_dir:
                walk(directory / name, prefix + ("    " if is_last else "│   "))

    walk(folder)
    return "\n".join(lines).rstrip() + "\n"
