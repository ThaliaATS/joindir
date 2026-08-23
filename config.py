"""Configuração do ShortFlow Copy: extensões aceitas, pastas/arquivos
ignorados. Cada valor é lido/salvo em um arquivo de texto simples
dentro da pasta "config", um por linha.
"""
from pathlib import Path


CONFIG_DIR = Path(__file__).resolve().parent / "config"
CONFIG_FILES = {
	"extensions": CONFIG_DIR / "extensoes.txt",
	"ignored_folders": CONFIG_DIR / "ignorar_pastas.txt",
	"ignored_suffixes": CONFIG_DIR / "ignorar_finais.txt",
	"ignored_files": CONFIG_DIR / "ignorar_arquivos.txt",
}


def ensure_configuration_files():
	CONFIG_DIR.mkdir(exist_ok=True)

	for file_path in CONFIG_FILES.values():
		file_path.touch(exist_ok=True)


def load_list(file_path: Path):
	return [
		line.strip()
		for line in file_path.read_text(encoding="utf-8").splitlines()
		if line.strip()
	]


def save_list(file_path: Path, values):
	values.sort(key=str.casefold)
	content = "\n".join(values)
	file_path.write_text(f"{content}\n" if content else "", encoding="utf-8")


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
