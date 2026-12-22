"""Interface de linha de comando do Joindir."""
from pathlib import Path
from typing import TypedDict


class CLIOptions(TypedDict):
    preset_folder: Path | None
    force_optimized: bool
    output_path: Path | None
    copy_to_clipboard: bool
    show_help: bool


def show_help() -> None:
    print("""
Joindir - Prepare projetos de código de forma simples para LLMs.

Uso:
  joindir [pasta] [opções]

Opções:
  -o, --optimized \tGera a saída no modo otimizado (remove comentários e espaços extras)
  -out, --output <arq> \tSalva o resultado diretamente no arquivo especificado
  -c, --clipboard \tCopia o resultado diretamente para a área de transferência
  -h, --help \t\tExibe esta mensagem de ajuda

Exemplos:
  joindir \t\t\tAbre a interface interativa completa
  joindir . \t\t\tAbre a seleção de arquivos para o diretório atual
  joindir . --optimized \tInicia a seleção no diretório atual com modo otimizado
  joindir . --output out.txt \tGera e salva o contexto diretamente sem prompts
  joindir . -c -o \t\tCopia o contexto otimizado do diretório atual direto para o clipboard
""")


def parse_cli_args(args: list[str]) -> CLIOptions:
    preset_folder = None
    force_optimized = False
    output_path = None
    copy_to_clipboard = False
    show_help_flag = False

    index = 0
    while index < len(args):
        arg = args[index]

        if arg in ("-h", "--help"):
            show_help_flag = True
        elif arg in ("-o", "--optimized"):
            force_optimized = True
        elif arg in ("-c", "--clipboard", "--copy"):
            copy_to_clipboard = True
        elif arg in ("-out", "--output", "-o2"):
            if index + 1 < len(args):
                output_path = Path(args[index + 1])
                index += 1
            else:
                print("Aviso: parâmetro --output requer o caminho do arquivo.")
        elif not arg.startswith("-") and preset_folder is None:
            candidate = Path(arg)
            if candidate.is_dir():
                preset_folder = candidate.resolve()
            else:
                print(f"Aviso: '{arg}' não é uma pasta válida.")
        index += 1

    return {
        "preset_folder": preset_folder,
        "force_optimized": force_optimized,
        "output_path": output_path,
        "copy_to_clipboard": copy_to_clipboard,
        "show_help": show_help_flag,
    }
