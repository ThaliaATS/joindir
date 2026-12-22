"""Escolha de pastas/arquivo via diálogo do sistema e varredura do
sistema de arquivos (respeitando configuração, segurança e .gitignore)."""
import fnmatch
import os
from pathlib import Path

from security import is_sensitive_filename


def _run_file_dialog(dialog_callable):
	"""Executa um di?logo nativo e garante a libera??o da janela Tk."""
	from tkinter import Tk

	root = Tk()
	try:
		root.withdraw()
		root.attributes("-topmost", True)
		return dialog_callable()
	finally:
		root.destroy()


def choose_folder():
	try:
		from tkinter import filedialog
		folder = _run_file_dialog(
			lambda: filedialog.askdirectory(title="Escolha uma pasta")
		)
		return Path(folder) if folder else None
	except Exception:
		return None


def choose_files():
	try:
		from tkinter import filedialog
		file_paths = _run_file_dialog(
			lambda: filedialog.askopenfilenames(title="Escolha um ou mais arquivos")
		)
		return [Path(file_path) for file_path in file_paths] if file_paths else []
	except Exception:
		return []


def choose_output_file():
	try:
		from tkinter import filedialog
		file_name = _run_file_dialog(
			lambda: filedialog.asksaveasfilename(
				title="Salvar copia.txt",
				initialfile="copia.txt",
				defaultextension=".txt",
				filetypes=[("Arquivo de texto", "*.txt")],
			)
		)
		return Path(file_name) if file_name else None
	except Exception:
		return None

def load_gitignore_patterns(folder: Path):
	"""Lê um .gitignore na raiz da pasta escolhida, se existir.

	Suporte simplificado: não trata negações ("!padrao") nem todas as
	regras da especificação oficial, mas cobre o caso comum de nomes
	de pasta/arquivo e padrões simples com curinga (*, ?).
	"""
	gitignore = folder / ".gitignore"

	if not gitignore.exists():
		return []

	patterns = []

	try:
		content = gitignore.read_text(encoding="utf-8", errors="ignore")
		for line in content.splitlines():
			line = line.strip()

			if not line or line.startswith("#") or line.startswith("!"):
				continue

			patterns.append(line.strip("/"))
	except OSError:
		pass

	return patterns


def matches_gitignore(relative_parts, patterns):
	if not patterns:
		return False

	relative_str = "/".join(relative_parts).casefold()

	for pattern in patterns:
		pattern = pattern.casefold()

		if any(fnmatch.fnmatch(part.casefold(), pattern) for part in relative_parts):
			return True

		if fnmatch.fnmatch(relative_str, pattern) or fnmatch.fnmatch(
			relative_str, f"*/{pattern}"
		):
			return True

	return False


def scan_folder(
	folder: Path,
	known_files: set[Path],
	configuration: dict,
	gitignore_patterns: list[str] | None = None,
	file_bases: dict | None = None,
	sensitive_files: set[Path] | None = None,
):
	"""Percorre a pasta em busca de arquivos válidos usando os.walk otimizado.

	- Poda diretórios ignorados imediatamente para evitar travessias lentas.
	- Detecta e isola arquivos sensíveis (.env, credenciais, chaves).
	- Se `file_bases` for passado, registra `arquivo -> pasta escolhida`.
	"""
	found_files = []
	gitignore_patterns = gitignore_patterns or []
	folder = folder.resolve()

	ignored_folders = configuration.get("ignored_folders", set())
	ignored_files = configuration.get("ignored_files", set())
	ignored_suffixes = configuration.get("ignored_suffixes", ())
	extensions = configuration.get("extensions", set())

	try:
		for root_str, dirnames, filenames in os.walk(folder, topdown=True):
			root_path = Path(root_str)

			# Poda rápida de pastas ignoradas no disco
			dirnames[:] = [
				d for d in dirnames
				if d.casefold() not in ignored_folders
				and not (
					gitignore_patterns
					and matches_gitignore(
						(root_path / d).relative_to(folder).parts, gitignore_patterns
					)
				)
			]

			for filename in filenames:
				file_path = (root_path / filename).resolve()
				filename_lower = filename.casefold()

				# 1. Proteção de Segurança: verificar arquivos sensíveis
				if is_sensitive_filename(filename):
					if sensitive_files is not None:
						sensitive_files.add(file_path)
					continue

				# 2. Arquivos ignorados por nome exato
				if filename_lower in ignored_files:
					continue

				# 3. Arquivos ignorados por sufixo
				if any(filename_lower.endswith(suffix) for suffix in ignored_suffixes):
					continue

				# 4. Extensão do arquivo
				if file_path.suffix.casefold() not in extensions:
					continue

				# 5. Regras do .gitignore
				if gitignore_patterns:
					relative_parts = file_path.relative_to(folder).parts
					if matches_gitignore(relative_parts, gitignore_patterns):
						continue

				if file_path in known_files:
					continue

				known_files.add(file_path)
				found_files.append(file_path)

				if file_bases is not None:
					file_bases[file_path] = folder

	except OSError as error:
		print(f"\nAviso: erro ao ler a pasta ({error}). Resultado pode estar incompleto.")

	return sorted(found_files, key=lambda item: str(item).casefold())


def read_file(file_path: Path) -> str | None:
	"""Retorna o conteúdo do arquivo como texto, ou None se binário ou inacessível."""
	try:
		content = file_path.read_text(encoding="utf-8")
		if "\x00" in content:
			return None
		return content
	except UnicodeDecodeError:
		try:
			content = file_path.read_text(encoding="latin-1", errors="replace")
			if "\x00" in content:
				return None
			return content
		except OSError:
			return None
	except OSError:
		return None
