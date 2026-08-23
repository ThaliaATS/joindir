"""Escolha de pastas/arquivo via diálogo do sistema e varredura do
sistema de arquivos (respeitando configuração e .gitignore)."""
import fnmatch
from pathlib import Path
from tkinter import Tk, filedialog


def choose_folder():
	root = Tk()
	root.withdraw()
	root.attributes("-topmost", True)
	folder = filedialog.askdirectory(title="Escolha uma pasta")
	root.destroy()
	return Path(folder) if folder else None


def choose_files():
	root = Tk()
	root.withdraw()
	root.attributes("-topmost", True)
	file_paths = filedialog.askopenfilenames(title="Escolha um ou mais arquivos")
	root.destroy()
	return [Path(f) for f in file_paths] if file_paths else []


def choose_output_file():
	root = Tk()
	root.withdraw()
	root.attributes("-topmost", True)

	file_name = filedialog.asksaveasfilename(
		title="Salvar copia.txt",
		initialfile="copia.txt",
		defaultextension=".txt",
		filetypes=[("Arquivo de texto", "*.txt")],
	)

	root.destroy()
	return Path(file_name) if file_name else None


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

	for line in gitignore.read_text(encoding="utf-8", errors="ignore").splitlines():
		line = line.strip()

		if not line or line.startswith("#") or line.startswith("!"):
			continue

		patterns.append(line.strip("/"))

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


def scan_folder(folder: Path, known_files: set[Path], configuration, gitignore_patterns=None, file_bases: dict | None = None):
	"""Percorre a pasta em busca de arquivos válidos.

	Se `file_bases` for passado, cada arquivo encontrado é registrado
	nesse dicionário como `arquivo -> pasta escolhida`, para depois ser
	possível montar o caminho relativo a essa pasta.
	"""
	found_files = []
	gitignore_patterns = gitignore_patterns or []
	folder = folder.resolve()

	try:
		walker = folder.rglob("*")

		while True:
			try:
				file_path = next(walker)
			except StopIteration:
				break
			except PermissionError as error:
				print(f"\nAviso: acesso negado, pulando: {error.filename}")
				continue

			if not file_path.is_file():
				continue

			if any(
				part.casefold() in configuration["ignored_folders"]
				for part in file_path.parts
			):
				continue

			name = file_path.name.casefold()

			if name in configuration["ignored_files"]:
				continue

			if any(name.endswith(suffix) for suffix in configuration["ignored_suffixes"]):
				continue

			if file_path.suffix.casefold() not in configuration["extensions"]:
				continue

			if gitignore_patterns:
				relative_parts = file_path.relative_to(folder).parts

				if matches_gitignore(relative_parts, gitignore_patterns):
					continue

			file_path = file_path.resolve()

			if file_path in known_files:
				continue

			known_files.add(file_path)
			found_files.append(file_path)

			if file_bases is not None:
				file_bases[file_path] = folder
	except OSError as error:
		print(f"\nAviso: erro ao ler a pasta ({error}). Resultado pode estar incompleto.")

	return sorted(found_files, key=lambda item: str(item).casefold())


def read_file(file_path: Path):
	"""Retorna o conteúdo do arquivo, ou None se não foi possível ler."""
	try:
		return file_path.read_text(encoding="utf-8")
	except UnicodeDecodeError:
		try:
			return file_path.read_text(encoding="latin-1", errors="replace")
		except OSError:
			return None
	except OSError:
		return None
