"""Módulo simples de segurança e proteção contra vazamento de dados sensíveis.

Identifica arquivos de configuração confidenciais, chaves privadas e
padrões óbvios de segredos para evitar envio acidental para LLMs.
"""
import fnmatch
import re
from pathlib import Path

# Nomes e padrões de arquivos sensíveis que NUNCA devem ser enviados
SENSITIVE_PATTERNS = {
	".env",
	".env.*",
	"*.env",
	"credentials.json",
	"secrets.json",
	"secret.json",
	"service-account*.json",
	"service_account*.json",
	"*.pem",
	"*.key",
	"*.pkcs12",
	"*.pfx",
	"*.p12",
	"*.keystore",
	"*.jks",
	"id_rsa",
	"id_rsa.pub",
	"id_ed25519",
	"id_ed25519.pub",
	"id_dsa",
	"id_ecdsa",
	"*.kdbx",
	"htpasswd",
	".htpasswd",
}

# Padrões de segredos óbvios em arquivos de texto
SECRET_PATTERNS = [
	(re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"), "Chave Privada"),
	(re.compile(r"\b(?:AKIA|ABIA|ACCA|ASIA)[0-9A-Z]{16}\b"), "AWS Access Key"),
	(re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{36,255}\b"), "GitHub Token"),
	(re.compile(r"\bsk-[a-zA-Z0-9_-]{20,}\b"), "API Key (formato OpenAI/compatível)"),
	(re.compile(r"\bxox[baprs]-[0-9a-zA-Z]{10,48}\b"), "Slack Token"),
]


def is_sensitive_filename(filename: str) -> bool:
	"""Verifica se o nome do arquivo corresponde a um padrão sensível."""
	name = filename.casefold()
	for pattern in SENSITIVE_PATTERNS:
		if fnmatch.fnmatch(name, pattern.casefold()):
			return True
	return False


def is_sensitive_file(file_path: Path) -> bool:
	"""Verifica se um caminho de arquivo é considerado sensível."""
	return is_sensitive_filename(file_path.name)


def detect_secrets_in_content(content: str) -> list[str]:
	"""Verifica se o conteúdo de texto contém padrões óbvios de segredos."""
	found = []
	for pattern, description in SECRET_PATTERNS:
		if pattern.search(content):
			if description not in found:
				found.append(description)
	return found

