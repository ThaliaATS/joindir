"""Opera??es de exporta??o do contexto gerado."""
from pathlib import Path

import pyperclip


def copy_text(text: str) -> None:
    """Copia o texto para a ?rea de transfer?ncia."""
    pyperclip.copy(text)


def save_text(text: str, destination: Path) -> None:
    """Salva o texto em UTF-8, criando a pasta de destino quando necess?rio."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text, encoding="utf-8")
