"""Gera??o de arvore textual de diretórios, respeitando as regras do Joindir."""
import os
from pathlib import Path

from scanner import load_gitignore_patterns, matches_gitignore
from security import is_sensitive_filename


def render_project_tree(folder: Path, configuration: dict) -> str:
    """Gera uma arvore iterativa com todos os tipos de arquivo, exceto itens ignorados.

    Links simb?licos s?o exibidos com '@' e nunca s?o percorridos, evitando ciclos.
    """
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
                        if entry.is_symlink():
                            lower = name.casefold()
                            if lower in ignored_folders:
                                continue
                            if is_sensitive_filename(name) or lower in ignored_files:
                                continue
                            if any(lower.endswith(suffix) for suffix in ignored_suffixes):
                                continue
                            if gitignore_patterns and matches_gitignore(
                                path.relative_to(folder).parts, gitignore_patterns
                            ):
                                continue
                            entries.append((name.casefold(), name, "link"))
                        elif entry.is_dir(follow_symlinks=False):
                            if name.casefold() in ignored_folders:
                                continue
                            relative = path.relative_to(folder).parts
                            if matches_gitignore(relative, gitignore_patterns):
                                continue
                            entries.append((name.casefold(), name, "dir"))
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
                            entries.append((name.casefold(), name, "file"))
                    except OSError:
                        continue
        except OSError:
            return []
        return sorted(entries, key=lambda item: (item[2] != "dir", item[0]))

    # Stack-based depth-first traversal: safe for deeply nested project trees.
    stack = []
    root_entries = visible_entries(folder)
    for index in range(len(root_entries) - 1, -1, -1):
        _sort, name, kind = root_entries[index]
        connector = "??? " if index == len(root_entries) - 1 else "??? "
        stack.append((folder / name, connector, name, kind))

    while stack:
        path, prefix, name, kind = stack.pop()
        is_dir = kind == "dir"
        # Each stack frame carries a precomputed connector through its prefix.
        connector = prefix[-4:] if prefix.endswith(("??? ", "??? ")) else ""
        parent_prefix = prefix[:-4] if connector else prefix
        lines.append(f"{parent_prefix}{connector}{name}{'/' if is_dir else '@' if kind == 'link' else ''}")

        if is_dir:
            children = visible_entries(path)
            child_prefix = parent_prefix + ("    " if connector == "??? " else "?   ")
            for index in range(len(children) - 1, -1, -1):
                _sort, child_name, child_kind = children[index]
                child_connector = "??? " if index == len(children) - 1 else "??? "
                stack.append((path / child_name, child_prefix + child_connector, child_name, child_kind))

    return "\n".join(lines).rstrip() + "\n"
