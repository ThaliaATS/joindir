"""Orquestra o fluxo do ShortFlow Copy: escolher pasta, selecionar
arquivos, gerar o texto final e o menu principal."""
import sys
from pathlib import Path

import pyperclip

from config import ensure_configuration_files, load_configuration
from content import build_entries, render_text
from scanner import choose_folder, choose_output_file, load_gitignore_patterns, scan_folder
from ui import edit_configurations, file_interface, select_menu


def finish(files, file_bases):
	entries, failed_files = build_entries(files, file_bases)
	normal_text = render_text(entries, optimize=False)
	optimized_text = render_text(entries, optimize=True)

	normal_tokens = len(normal_text) // 4
	optimized_tokens = len(optimized_text) // 4
	economy = 100 - (optimized_tokens / normal_tokens * 100 if normal_tokens else 0)

	choice = select_menu(
		[
			("Copiar para área de transferência", "copy"),
			(f"Copiar otimizado  (~{optimized_tokens:,} tokens, -{economy:.0f}%)", "copy_opt"),
			("Salvar como copia.txt", "save"),
			("Salvar otimizado como copia.txt", "save_opt"),
			("Cancelar", "cancel"),
		],
		header=f"Arquivos selecionados: {len(files)} | Normal: ~{normal_tokens:,} tokens\n",
	)

	optimized = choice in ("copy_opt", "save_opt")
	text = optimized_text if optimized else normal_text

	if choice in ("copy", "copy_opt"):
		pyperclip.copy(text)
		print("\nConteúdo copiado para a área de transferência!")
	elif choice in ("save", "save_opt"):
		destination = choose_output_file()

		if not destination:
			print("Operação cancelada.")
			return

		destination.write_text(text, encoding="utf-8")
		print(f"\nArquivo salvo em:\n{destination}")
	else:
		print("Cancelado.")
		return

	print(f"\nArquivos          : {len(files)}")
	print(f"Caracteres        : {len(text):,}")
	print(f"Tamanho           : {len(text) / 1024:.1f} KB")
	print(f"Tokens (estimado) : ~{len(text) // 4:,}")

	if failed_files:
		print(f"\nAviso: {len(failed_files)} arquivo(s) não puderam ser lidos e ficaram vazios:")
		for file_path in failed_files:
			print(f"  - {file_path}")


def generate_file(preset_folder: Path = None):
	configuration = load_configuration()
	folder = preset_folder or choose_folder()

	if not folder:
		return

	gitignore_patterns = load_gitignore_patterns(folder)

	if gitignore_patterns:
		print(f"\n.gitignore encontrado em {folder} — aplicando {len(gitignore_patterns)} padrão(ões).")

	known_files = set()
	file_bases: dict = {}
	files = scan_folder(folder, known_files, configuration, gitignore_patterns, file_bases)
	result = file_interface(files, known_files, configuration, file_bases)

	if result != "ok":
		print("Cancelado.")
		return

	finish(files, file_bases)


def wellcome():
	return r"""
    .---.   .-'''-.                                          
    |   |  '   _    \               _______                  
    '---'/   /` '.   \ .--.  _..._  \  ___ `'.   .--.        
    .---.   |     \  ' |__|.'     '. ' |--.\  \  |__|        
    |   |   '      |  '.--.   .-.   .| |    \  ' .--.-,.--.  
    |   \    \     / / |  |  '   '  || |     |  '|  |  .-. | 
    |   |`.   ` ..' /  |  |  |   |  || |     |  ||  | |  | | 
    |   |   '-...-'`   |  |  |   |  || |     ' .'|  | |  | | 
    |   |              |  |  |   |  || |___.' /' |  | |  '-  
    |   |              |__|  |   |  /_______.'/  |__| |      
 __.'   '                 |  |   |  \_______|/      | |      
|      '                  |  |   |  |               |_|      
|____.'                   '--'   '--'                        

    Criado por: ThaliaATS
    Versão: 1.260802v
"""


def main():
	ensure_configuration_files()

	preset_folder = None

	if len(sys.argv) > 1:
		candidate = Path(sys.argv[1])

		if candidate.is_dir():
			preset_folder = candidate
		else:
			print(f"\nAviso: '{sys.argv[1]}' não é uma pasta válida. Ignorando.")

	if preset_folder is not None:
		generate_file(preset_folder=preset_folder)
		input("\nPressione Enter para continuar...")

	while True:
		choice = select_menu(
			[
				("Gerar arquivo", "generate"),
				("Editar configurações", "edit"),
				("Sair", "exit"),
			],
			header=wellcome(),
		)

		if choice == "generate":
			generate_file()
		elif choice == "edit":
			edit_configurations()
		else:
			return
