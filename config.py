"""Configuração de pastas e arquivos ignorados/incluídos.

Cada valor é lido e salvo em um arquivo de texto simples dentro da
pasta "config", um por linha.
"""
import os
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    user_config_root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    CONFIG_DIR = user_config_root / "Joindir" / "config"
else:
    CONFIG_DIR = Path(__file__).resolve().parent / "config"
CONFIG_FILES = {
	"extensions": CONFIG_DIR / "extensoes.txt",
	"ignored_folders": CONFIG_DIR / "ignorar_pastas.txt",
	"ignored_suffixes": CONFIG_DIR / "ignorar_finais.txt",
	"ignored_files": CONFIG_DIR / "ignorar_arquivos.txt",
}

DEFAULT_CONFIG = {
	"extensions": [
		".css", ".html", ".ini", ".js", ".json", ".jsx",
		".md", ".py", ".sh", ".sql", ".toml", ".ts",
		".tsx", ".txt", ".yaml", ".yml",
	],
	"ignored_folders": [
		".cache", ".git", ".gradle", ".hg", ".idea", ".mypy_cache",
		".next", ".nuxt", ".pytest_cache", ".svn", ".terraform",
		".turbo", ".venv", ".vscode", "__pycache__", "bin", "build",
		"coverage", "dist", "env", "node_modules", "obj", "out",
		"target", "vendor", "venv",
	],
	"ignored_suffixes": [
		"-lock.json", ".bak", ".class", ".dll", ".exe", ".lock",
		".log", ".map", ".min.js", ".o", ".pyc", ".so", ".tmp",
	],
	"ignored_files": [
		".DS_Store", ".gitattributes", ".gitignore", "Cargo.lock",
		"composer.lock", "package-lock.json", "pnpm-lock.yaml",
		"poetry.lock", "Thumbs.db", "yarn.lock",
	],
}


def ensure_configuration_files():
	"""Garante que os arquivos de configuração existam com valores padrão."""
	CONFIG_DIR.mkdir(parents=True, exist_ok=True)

	for key, file_path in CONFIG_FILES.items():
		if not file_path.exists() or file_path.stat().st_size == 0:
			save_list(file_path, DEFAULT_CONFIG.get(key, []))


def load_list(file_path: Path):
    if not file_path.exists():
        return []
    try:
        content = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(
            f"Configuração inválida em '{file_path}': o arquivo deve estar em UTF-8."
        ) from error
    return [line.strip() for line in content.splitlines() if line.strip()]


def save_list(file_path: Path, values):
    unique_values = {}
    for value in values:
        cleaned = str(value).strip()
        if cleaned:
            unique_values.setdefault(cleaned.casefold(), cleaned)
    ordered_values = sorted(unique_values.values(), key=str.casefold)
    content = "\n".join(ordered_values)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = file_path.with_name(f"{file_path.name}.tmp")
    try:
        temporary_path.write_text(f"{content}\n" if content else "", encoding="utf-8")
        temporary_path.replace(file_path)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()

def normalize_extension(value: str) -> str:
	value = value.strip()

	if not value:
		return value

	if not value.startswith("."):
		value = f".{value}"

	return value.casefold()


def normalize_plain(value: str) -> str:
	return value.strip()


NORMALIZERS = {
	"extensions": normalize_extension,
	"ignored_folders": normalize_plain,
	"ignored_suffixes": normalize_plain,
	"ignored_files": normalize_plain,
}


def load_configuration():
	ensure_configuration_files()

	return {
		"extensions": {
			normalize_extension(value)
			for value in load_list(CONFIG_FILES["extensions"])
		},
		"ignored_folders": {
			value.casefold()
			for value in load_list(CONFIG_FILES["ignored_folders"])
		},
		"ignored_suffixes": tuple(
			value.casefold()
			for value in load_list(CONFIG_FILES["ignored_suffixes"])
		),
		"ignored_files": {
			value.casefold()
			for value in load_list(CONFIG_FILES["ignored_files"])
		},
	}
