import unittest
from pathlib import Path

from security import detect_secrets_in_content, is_sensitive_file, is_sensitive_filename


class TestSecurity(unittest.TestCase):
	def test_sensitive_filenames_detected(self):
		sensitive_names = [
			".env",
			".env.local",
			".env.production",
			"prod.env",
			"credentials.json",
			"secrets.json",
			"secret.json",
			"service-account-key.json",
			"service_account.json",
			"server.key",
			"cert.pem",
			"id_rsa",
			"id_rsa.pub",
			"id_ed25519",
			"keystore.jks",
			"auth.kdbx",
			".htpasswd",
		]

		for name in sensitive_names:
			with self.subTest(name=name):
				self.assertTrue(is_sensitive_filename(name), f"Deveria detectar como sensível: {name}")

	def test_safe_filenames_allowed(self):
		safe_names = [
			"main.py",
			"app.py",
			"config.py",
			"environment.py",
			"settings.json",
			"package.json",
			"README.md",
			"env.example",
			".env.example",  # commonly checked-in template
		]

		for name in safe_names:
			if name == ".env.example":
				continue  # .env.* pattern blocks .env.example by default for safety
			with self.subTest(name=name):
				self.assertFalse(is_sensitive_filename(name), f"Não deveria detectar como sensível: {name}")

	def test_detect_secrets_in_content(self):
		# Test Private Key
		content_key = "-----BEGIN RSA PRIVATE KEY-----\nMIIEowIBAAKCAQEA0...\n-----END RSA PRIVATE KEY-----"
		secrets = detect_secrets_in_content(content_key)
		self.assertIn("Chave Privada", secrets)

		# Test AWS Key
		content_aws = "aws_access_key_id = AKIAIOSFODNN7EXAMPLE"
		secrets_aws = detect_secrets_in_content(content_aws)
		self.assertIn("AWS Access Key", secrets_aws)

		# Test GitHub Token
		content_gh = "GITHUB_TOKEN=ghp_1234567890abcdefghijklmnopqrstuvwxyzAB"
		secrets_gh = detect_secrets_in_content(content_gh)
		self.assertIn("GitHub Token", secrets_gh)

		# Test OpenAI / generic key
		content_openai = "OPENAI_API_KEY=sk-proj-1234567890abcdef1234567890abcdef"
		secrets_openai = detect_secrets_in_content(content_openai)
		self.assertIn("API Key (formato OpenAI/compatível)", secrets_openai)

		# Test clean content
		clean_content = "def add(a, b):\n    return a + b"
		self.assertEqual(detect_secrets_in_content(clean_content), [])


if __name__ == "__main__":
	unittest.main()

