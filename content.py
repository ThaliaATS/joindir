"""Processamento do conteúdo dos arquivos antes de virar texto final:
remoção de comentários de versão, caminhos relativos estruturados e
otimização segura para reduzir tokens enviados para a LLM."""
import re
from pathlib import Path

from scanner import read_file
from security import detect_secrets_in_content

VERSION_COMMENT_RE = re.compile(r"\bvers", re.IGNORECASE)
LINE_COMMENT_PREFIXES = ("#", "//")
BLOCK_COMMENT_TOKENS = (("/*", "*/"), ("<!--", "-->"))


def strip_version_comment(content: str) -> str:
	"""Remove um comentário de versão no topo do arquivo, se houver."""
	stripped = content.lstrip()
	leading_ws_len = len(content) - len(stripped)

	def cut(end_pos: int) -> str:
		return content[leading_ws_len + end_pos:].lstrip("\n")

	if stripped.startswith("#") or stripped.startswith("//"):
		newline_pos = stripped.find("\n")
		line = stripped if newline_pos == -1 else stripped[:newline_pos]

		if VERSION_COMMENT_RE.search(line):
			end_pos = len(line) if newline_pos == -1 else newline_pos
			return cut(end_pos)

		return content

	for start_token, end_token in BLOCK_COMMENT_TOKENS:
		if stripped.startswith(start_token):
			end_idx = stripped.find(end_token, len(start_token))

			if end_idx != -1:
				block = stripped[:end_idx + len(end_token)]

				if VERSION_COMMENT_RE.search(block):
					return cut(end_idx + len(end_token))

			break

	return content


def _collapse_internal_spaces(line: str) -> str:
	"""Colapsa 2+ espaços seguidos em 1 espaço só, preservando a indentação inicial."""
	indent_len = len(line) - len(line.lstrip(" \t"))
	indent, rest = line[:indent_len], line[indent_len:]
	rest = re.sub(r" {2,}", " ", rest)
	return indent + rest


def _strip_comment_only_lines(content: str, is_markdown: bool = False) -> str:
	"""Remove linhas sem código (em branco ou apenas comentários).

	Para arquivos Markdown, cabeçalhos iniciados com '#' NÃO são tratados
	como comentários, preservando a hierarquia do documento.
	"""
	result = []
	in_block = False
	block_end = ""

	line_prefixes = () if is_markdown else LINE_COMMENT_PREFIXES
	block_tokens = (("<!--", "-->"),) if is_markdown else BLOCK_COMMENT_TOKENS

	for line in content.splitlines():
		stripped = line.strip()

		if in_block:
			if block_end in stripped:
				in_block = False
			continue

		if not stripped:
			continue

		if line_prefixes and any(stripped.startswith(prefix) for prefix in line_prefixes):
			continue

		is_block_start = False

		for start_token, end_token in block_tokens:
			if stripped.startswith(start_token):
				is_block_start = True

				if end_token in stripped[len(start_token):]:
					break

				in_block = True
				block_end = end_token
				break

		if is_block_start:
			continue

		result.append(line)

	return "\n".join(result)


def optimize_content(content: str, is_markdown: bool = False) -> str:
	"""Reduz o tamanho do conteúdo para diminuir tokens com segurança."""
	content = _strip_comment_only_lines(content, is_markdown=is_markdown)
	lines = []

	for line in content.splitlines():
		line = _collapse_internal_spaces(line.rstrip())

		if line.strip():
			lines.append(line)

	return "\n".join(lines)


def relative_display_path(file_path: Path, file_bases: dict) -> str:
	"""Retorna o caminho com barras normais a partir da pasta escolhida."""
	base = file_bases.get(file_path)

	if base is None:
		return str(file_path).replace("\\", "/")

	try:
		relative = file_path.relative_to(base)
		path_obj = Path(base.name) / relative
		return str(path_obj).replace("\\", "/")
	except ValueError:
		return str(file_path).replace("\\", "/")


def build_entries(files: list[Path], file_bases: dict):
	"""Lê os arquivos e devolve a lista de entradas, arquivos com falha e segredos detectados."""
	entries = []
	failed_files = []
	secrets_detected = {}

	for file_path in files:
		content = read_file(file_path)

		if content is None:
			failed_files.append(file_path)
			content = ""
		else:
			content = strip_version_comment(content)
			found_secrets = detect_secrets_in_content(content)
			if found_secrets:
				secrets_detected[file_path] = found_secrets

		is_markdown = file_path.suffix.casefold() == ".md"
		display_path = relative_display_path(file_path, file_bases)
		entries.append((display_path, content, is_markdown))

	return entries, failed_files, secrets_detected


def render_text(entries: list, project_name: str | None = None, optimize: bool = False) -> str:
	"""Renderiza o contexto estruturado pronto para LLMs."""
	if not entries:
		return ""

	if not project_name:
		first_path = entries[0][0]
		project_name = first_path.split("/")[0] if "/" in first_path else "Projeto"

	header_parts = [
		f"PROJECT: {project_name}",
		"",
		"FILES:",
	]

	for display_path, _, _ in entries:
		header_parts.append(f"- {display_path}")

	header_parts.append("")
	header_parts.append("=" * 40)
	header_parts.append("")

	body_parts = []
	for display_path, content, is_md in entries:
		body = optimize_content(content, is_markdown=is_md) if optimize else content
		body_parts.append(f"FILE: {display_path}\n\n{body}")

	separator = "\n\n" + ("=" * 40) + "\n\n"
	full_body = separator.join(body_parts)

	return "\n".join(header_parts) + full_body + "\n"
