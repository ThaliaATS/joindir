"""Orquestra o fluxo principal do Joindir: varredura, segurança,
seleção de arquivos, otimização e geração de contexto para LLMs."""

import sys
from pathlib import Path
from typing import TypedDict


from config import ensure_configuration_files, load_configuration
from content import build_entries, render_text
from scanner import choose_folder, choose_output_file, load_gitignore_patterns, scan_folder
from ui import edit_configurations, file_interface, select_menu
from tree import render_project_tree
from cli import parse_cli_args, show_help
from export import copy_text, save_text

class ContextAddition(TypedDict):
	name: str
	text: str


SEP_CHAR = "="
SEP_NUM = 60

# Configura stdout/stderr para UTF-8 de forma segura em terminais Windows
if hasattr(sys.stdout, "reconfigure"):
	try:
		sys.stdout.reconfigure(encoding="utf-8", errors="replace")
	except Exception:
		pass

if hasattr(sys.stderr, "reconfigure"):
	try:
		sys.stderr.reconfigure(encoding="utf-8", errors="replace")
	except Exception:
		pass


def show_sensitive_files_warning(sensitive_files: set[Path]):
	if not sensitive_files:
		return

	print("\n" + SEP_CHAR * SEP_NUM)
	print("[!] ARQUIVOS POTENCIALMENTE SENSÍVEIS EXCLUÍDOS")
	print(SEP_CHAR * SEP_NUM)
	print("Os seguintes arquivos foram ignorados por segurança:")
	for s_file in sorted(sensitive_files):
		print(f"  - {s_file.name}")
	print("\nEles NÃO serão incluídos no contexto para a IA.")
	print(SEP_CHAR * SEP_NUM + "\n")


def show_secrets_warning(secrets_detected: dict[Path, list[str]]):
	if not secrets_detected:
		return

	print("\n" + SEP_CHAR * SEP_NUM)
	print("[!] AVISO: POSSÍVEIS SEGREDOS / TOKENS DETECTADOS")
	print(SEP_CHAR * SEP_NUM)
	print("Padrões suspeitos foram encontrados no conteúdo dos arquivos:")
	for file_path, patterns in secrets_detected.items():
		print(f"  - {file_path.name}: {', '.join(patterns)}")
	print(SEP_CHAR * SEP_NUM + "\n")


def finish(
	files: list[Path],
	file_bases: dict,
	auto_action: str | None = None,
	output_path: Path | None = None,
	force_optimized: bool = False,
	extra_context: list[ContextAddition] | None = None,
) -> str | None:
	if not files and not extra_context:
		print("Nenhum arquivo ou \u00e1rvore para processar.")
		return None

	entries, failed_files, secrets_detected = build_entries(files, file_bases)

	normal_text = render_text(entries, optimize=False)
	optimized_text = render_text(entries, optimize=True)
	if extra_context:
		addition = ("\n\n" + ("=" * 40) + "\n\n").join(
			item["text"].rstrip() for item in extra_context if item.get("text", "").strip()
		)
		if addition:
			separator = ("\n\n" if normal_text else "") + ("=" * 40) + "\n\n"
			normal_text += separator + addition + "\n"
			optimized_text += separator + addition + "\n"
	normal_tokens = len(normal_text) // 4
	optimized_tokens = len(optimized_text) // 4
	economy = 100 - (optimized_tokens / normal_tokens * 100 if normal_tokens else 0)

	choice = auto_action
	if choice is None:
		show_secrets_warning(secrets_detected)
		choice = select_menu(
			[
				("Copiar para área de transferência", "copy"),
				(f"Copiar otimizado  (~{optimized_tokens:,} tokens, -{economy:.0f}%)", "copy_opt"),
				("Salvar como copia.txt", "save"),
				("Salvar otimizado como copia.txt", "save_opt"),
				("Cancelar", "cancel"),
			],
			header=f"Arquivos selecionados: {len(files)} | árvores: {len(extra_context or [])} | Normal: ~{normal_tokens:,} tokens\n",
		)

	if not choice or choice == "cancel":
		return None

	optimized = force_optimized or choice in ("copy_opt", "save_opt")
	text = optimized_text if optimized else normal_text
	success_msg = ""

	if choice in ("copy", "copy_opt"):
		try:
			copy_text(text)
			success_msg = "[OK] Conteúdo copiado para a área de transferência com sucesso!"
		except Exception as err:
			success_msg = f"[ERRO] Falha ao copiar para o clipboard: {err}"
	elif choice in ("save", "save_opt"):
		destination = output_path or choose_output_file()

		if not destination:
			return None

		try:
			save_text(text, destination)
			success_msg = f"[OK] Arquivo salvo com sucesso em:\n{destination}"
		except OSError as err:
			success_msg = f"[ERRO] Falha ao salvar o arquivo: {err}"

	# Se for modo batch CLI, exibe direto no stdout
	if auto_action is not None:
		print(f"\n{success_msg}\n")
		print(f"Arquivos          : {len(files)}")
		print(f"\u00e1rvores           : {len(extra_context or [])}")
		print(f"Itens de contexto : {len(files) + len(extra_context or [])}")
		print(f"Caracteres        : {len(text):,}")
		print(f"Tamanho           : {len(text) / 1024:.1f} KB")
		print(f"Tokens (estimado) : ~{len(text) // 4:,}")
		if failed_files:
			print(f"\nAviso: {len(failed_files)} arquivo(s) não puderam ser lidos:")
			for f_path in failed_files:
				print(f"  - {f_path}")
		return "exit"

	# Modo interativo: exibe o resumo em tela formatada e opções de próximos passos
	summary_lines = [
		SEP_CHAR * SEP_NUM,
		success_msg,
		SEP_CHAR * SEP_NUM,
		"",
		f"Arquivos          : {len(files)}",
		f"\u00e1rvores           : {len(extra_context or [])}",
		f"Itens de contexto : {len(files) + len(extra_context or [])}",
		f"Caracteres        : {len(text):,}",
		f"Tamanho           : {len(text) / 1024:.1f} KB",
		f"Tokens (estimado) : ~{len(text) // 4:,}",
		f"Modo              : {'Otimizado (-' + f'{economy:.0f}%' + ')' if optimized else 'Normal'}",
	]

	if failed_files:
		summary_lines.append(f"\nAviso: {len(failed_files)} arquivo(s) não puderam ser lidos.")

	if secrets_detected:
		summary_lines.append(f"Aviso: padrões suspeitos de segredos foram detectados em {len(secrets_detected)} arquivo(s).")

	summary_lines.append("\nO que deseja fazer agora?\n")
	header_text = "\n".join(summary_lines)

	next_choice = select_menu(
		[
			("Gerar novo arquivo (escolher nova pasta)", "new"),
			("Editar seleção atual", "reedit"),
			("Voltar ao menu principal", "main_menu"),
			("Sair", "exit"),
		],
		header=header_text,
		footer_hint="[↑↓] mover  [Enter] selecionar  [Esc] menu principal",
	)

	return next_choice or "main_menu"


def generate_file(
	preset_folder: Path | None = None,
	batch_mode: bool = False,
	output_path: Path | None = None,
	copy_to_clipboard: bool = False,
	force_optimized: bool = False,
):
	configuration = load_configuration()
	current_preset = preset_folder

	while True:
		folder = current_preset or choose_folder()

		if not folder:
			return

		gitignore_patterns = load_gitignore_patterns(folder)
		if gitignore_patterns:
			print(f"\n.gitignore encontrado em {folder} — aplicando {len(gitignore_patterns)} padrão(ões).")

		known_files = set()
		file_bases: dict = {}
		sensitive_files: set[Path] = set()

		files = scan_folder(
			folder,
			known_files,
			configuration,
			gitignore_patterns,
			file_bases,
			sensitive_files=sensitive_files,
		)

		show_sensitive_files_warning(sensitive_files)

		if not files:
			print("Nenhum arquivo correspondente encontrado.")
			if batch_mode:
				return
			current_preset = None
			continue

		if batch_mode:
			base_action = "copy" if copy_to_clipboard or not output_path else "save"
			action = f"{base_action}_opt" if force_optimized else base_action
			finish(files, file_bases, auto_action=action, output_path=output_path, force_optimized=force_optimized)
			return

		extra_context = []
		while True:
			result = file_interface(files, known_files, configuration, file_bases, sensitive_files=sensitive_files, extra_context=extra_context)

			if result != "ok":
				return

			next_action = finish(files, file_bases, force_optimized=force_optimized, extra_context=extra_context)

			if next_action == "reedit":
				continue
			elif next_action == "new":
				current_preset = None
				break  # reinicia o loop para escolher outra pasta
			elif next_action == "exit":
				sys.exit(0)
			else:  # "main_menu" ou cancel
				return


def welcome():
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
    Versão: β1.261222
"""


def generate_tree_to_clipboard():
    """Gera e copia a \u00e1rvore completa de uma pasta escolhida."""
    folder = choose_folder()
    if not folder:
        return
    tree_text = render_project_tree(folder, load_configuration())
    choice = select_menu(
        [
            ("Copiar \u00e1rvore para \u00e1rea de transfer\u00eancia", "copy"),
            ("Salvar \u00e1rvore como arvore.txt", "save"),
            ("Voltar", "back"),
        ],
        header=f"\u00c1rvore do projeto: {folder}\n\n{tree_text[:12000]}",
    )
    if choice == "copy":
        try:
            pyperclip.copy(tree_text)
            print("[OK] \u00c1rvore copiada para a \u00e1rea de transfer\u00eancia.")
        except Exception as error:
            print(f"[ERRO] N\u00e3o foi poss\u00edvel copiar: {error}")
    elif choice == "save":
        destination = choose_output_file()
        if destination:
            destination.write_text(tree_text, encoding="utf-8")
            print(f"[OK] \u00c1rvore salva em: {destination}")



def main():
	ensure_configuration_files()

	if len(sys.argv) > 1:
		opts = parse_cli_args(sys.argv[1:])

		if opts["show_help"]:
			show_help()
			return

		if opts["output_path"] or opts["copy_to_clipboard"]:
			target_dir = opts["preset_folder"] or Path.cwd()
			generate_file(
				preset_folder=target_dir,
				batch_mode=True,
				output_path=opts["output_path"],
				copy_to_clipboard=opts["copy_to_clipboard"],
				force_optimized=opts["force_optimized"],
			)
			return

		if opts["preset_folder"] is not None:
			generate_file(
				preset_folder=opts["preset_folder"],
				force_optimized=opts["force_optimized"],
			)
			return

	while True:
		choice = select_menu(
			[
				("Gerar arquivo", "generate"),
				("Gerar \u00e1rvore do projeto", "tree"),
				("Editar configurações", "edit"),
				("Sair", "exit"),
			],
			header=welcome(),
		)

		if choice == "generate":
			generate_file()
		elif choice == "tree":
			generate_tree_to_clipboard()
		elif choice == "edit":
			edit_configurations()
		else:
			return