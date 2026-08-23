"""Processamento do conteúdo dos arquivos antes de virar texto final:
remoção do comentário de versão, caminho relativo à pasta escolhida e
otimização para reduzir a quantidade de tokens enviada a uma IA."""
import re
from pathlib import Path

from scanner import read_file


VERSION_COMMENT_RE = re.compile(r"\bvers", re.IGNORECASE)
LINE_COMMENT_PREFIXES = ("#", "//")
BLOCK_COMMENT_TOKENS = (("/*", "*/"), ("<!--", "-->"))


def strip_version_comment(content: str) -> str:
	"""Remove um comentário de versão no topo do arquivo, se houver.

	Suporta comentário de linha (# ou //) e de bloco (/* ... */ ou
	<!-- ... -->), desde que o texto do comentário contenha "vers"
	(versão/version/versao). Também remove as linhas em branco que
	sobrarem logo em seguida.
	"""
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
	"""Colapsa 2+ espaços seguidos em 1 espaço só, preservando a
	indentação inicial da linha (tabs ou espaços)."""
	indent_len = len(line) - len(line.lstrip(" \t"))
	indent, rest = line[:indent_len], line[indent_len:]
	rest = re.sub(r" {2,}", " ", rest)
	return indent + rest


def _strip_comment_only_lines(content: str) -> str:
	"""Remove linhas que não têm código nenhum: linhas em branco e
	linhas que são só comentário — inclusive um bloco /* ... */ ou
	<!-- ... --> espalhado por várias linhas (ex: cabeçalho JSDoc).

	Não mexe em comentário que vem depois de código na mesma linha
	(ex: "x = 1  // nota"), pois isso exigiria entender a sintaxe de
	cada linguagem para não confundir com string/URL.
	"""
	result = []
	in_block = False
	block_end = ""

	for line in content.splitlines():
		stripped = line.strip()

		if in_block:
			if block_end in stripped:
				in_block = False
			continue

		if not stripped:
			continue

		if any(stripped.startswith(prefix) for prefix in LINE_COMMENT_PREFIXES):
			continue

		is_block_start = False

		for start_token, end_token in BLOCK_COMMENT_TOKENS:
			if stripped.startswith(start_token):
				is_block_start = True

				if end_token in stripped[len(start_token):]:
					break  # comentário de bloco inteiro nessa mesma linha

				in_block = True
				block_end = end_token
				break

		if is_block_start:
			continue

		result.append(line)

	return "\n".join(result)


def optimize_content(content: str) -> str:
	"""Reduz o tamanho do conteúdo para diminuir tokens ao enviar para
	uma IA:

	- remove linhas sem código (em branco ou só com comentário,
	  inclusive blocos /* ... */ e <!-- ... --> de várias linhas)
	- colapsa espaços internos repetidos em 1 só (preserva indentação)
	- remove espaços sobrando no fim das linhas

	Não mexe em comentário no fim de uma linha de código, nem na
	indentação em si, para não perder o entendimento da estrutura.
	"""
	content = _strip_comment_only_lines(content)
	lines = []

	for line in content.splitlines():
		line = _collapse_internal_spaces(line.rstrip())

		if line.strip():
			lines.append(line)

	return "\n".join(lines)


def relative_display_path(file_path: Path, file_bases: dict) -> str:
	"""Retorna o caminho a partir da pasta escolhida (incluindo o nome
	dela), em vez do caminho absoluto completo."""
	base = file_bases.get(file_path)

	if base is None:
		return str(file_path)

	try:
		relative = file_path.relative_to(base)
	except ValueError:
		return str(file_path)

	return str(Path(base.name) / relative)


def build_entries(files, file_bases):
	"""Lê cada arquivo uma única vez e devolve (caminho_relativo, conteudo),
	já com o comentário de versão removido."""
	entries = []
	failed_files = []

	for file_path in files:
		content = read_file(file_path)

		if content is None:
			failed_files.append(file_path)
			content = ""
		else:
			content = strip_version_comment(content)

		entries.append((relative_display_path(file_path, file_bases), content))

	return entries, failed_files


def render_text(entries, optimize: bool = False) -> str:
	parts = []

	for display_path, content in entries:
		body = optimize_content(content) if optimize else content
		parts.extend((display_path, "", body, ""))

	return "\n".join(parts)
