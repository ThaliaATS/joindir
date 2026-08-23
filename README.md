# joindir

## Versão β1.260823

<p align="center">
  <img src="./preview.png" style="border-radius: 24px" alt="Preview" width="700">
</p>

Ferramenta de linha de comando para **juntar o conteúdo de vários arquivos de um projeto em um único texto estruturado**, pronto para enviar a modelos de IA (ChatGPT, Claude, Gemini, etc.).

A ideia é simples: você aponta uma ou mais pastas, o `joindir` varre os arquivos de forma ultra-rápida, filtra arquivos desnecessários ou sensíveis (como `.env` e credenciais) e monta um texto com índice e delimitadores claros. Ao final, você pode copiar direto para a área de transferência ou salvar em `.txt`.

---

## 🚀 Principais Recursos

- **Varredura Otimizada (Pruned Walk)**: Travessia rápida que pula e poda pastas pesadas (`node_modules`, `.git`, `venv`, `dist`, `.cache`) diretamente no disco.
- **Proteção Anti-Vazamento (Security)**: Bloqueia automaticamente `.env`, `.env.*`, `credentials.json`, `secrets.json`, chaves privadas (`*.pem`, `*.key`, `id_rsa`) e alerta sobre possíveis tokens e API keys no conteúdo.
- **Formato Estruturado para LLMs**: Inclui cabeçalho com nome do projeto, índice de arquivos incluídos e delimitadores padronizados.
- **Otimização Segura de Tokens**: Remove comentários e espaços extras sem quebrar indentação, strings ou títulos em Markdown (`.md`).
- **Interface no Terminal (TUI)**: Navegação por teclado com revisão de arquivos, adição de pastas/arquivos, feedback com resumo de métricas e editor de configurações com valores pré-preenchidos.
- **Suporte a CLI e Automação**: Execute com flags diretas (`-o`, `-out`, `-c`) para fluxos de trabalho rápidos no terminal.
- **Suporte a `.gitignore`**: Aplica automaticamente os padrões do `.gitignore` da raiz do projeto.

---

## 📄 Formato da Saída

O texto gerado segue um padrão limpo e compreensível para qualquer LLM:

```text
PROJECT: meu-projeto

FILES:
- src/main.py
- src/utils.py

========================================

FILE: src/main.py

<conteúdo do arquivo>

========================================

FILE: src/utils.py

<conteúdo do arquivo>
```

---

## 📦 Instalação (Windows)

1. Tenha o Python 3 instalado.
2. Baixe ou clone este repositório.
3. *(Opcional, recomendado)* Execute `instalar_joindir_no_path.bat` para adicionar a pasta ao PATH do usuário no Windows.
4. Digite `joindir` em qualquer terminal.

> **Nota:** Se preferir não mexer no PATH, utilize o atalho `joindir.cmd` diretamente na pasta do projeto.

---

## 💻 Como Usar

### 1. Modo Interativo (TUI)

```bash
# Abre o menu principal interativo
joindir

# Abre a seleção de arquivos diretamente na pasta atual
joindir .

# Abre a seleção de arquivos em uma pasta específica
joindir "C:\meu-projeto"
```

**Atalhos no Seletor de Arquivos:**
- `↑` / `↓` — Mover o cursor
- `Del` / `Backspace` — Remover o arquivo selecionado da lista
- `A` — Adicionar outra pasta à seleção
- `F` — Adicionar arquivos avulsos
- `Enter` — Confirmar seleção e ir para a etapa final
- `Esc` — Cancelar

**Após Copiar ou Salvar:**
O Joindir exibe um painel completo com contagem de arquivos, caracteres, tamanho em KB, tokens estimados e opções de próximos passos:
- **Gerar novo arquivo (escolher nova pasta)**
- **Editar seleção atual**
- **Voltar ao menu principal**
- **Sair**

### 2. Modo Linha de Comando (CLI / Automação)

Você pode rodar comandos diretos sem passar pela TUI:

```bash
# Copiar o contexto da pasta atual direto para a área de transferência
joindir . --clipboard

# Copiar o contexto otimizado (menos tokens) direto para o clipboard
joindir . -c -o

# Gerar e salvar o contexto em um arquivo txt específico
joindir . --output context.txt

# Gerar e salvar a versão otimizada
joindir . --optimized --output context.txt
```

---

## 🔒 Proteção e Segurança

O Joindir foi projetado para evitar o envio acidental de informações confidenciais para IAs:

- **Arquivos Sensíveis Bloqueados**: `.env`, `.env.*`, `credentials.json`, `secrets.json`, `service-account*.json`, `*.pem`, `*.key`, `id_rsa`, `id_ed25519`, `*.jks`, `*.kdbx`, `.htpasswd`, entre outros.
- **Detecção de Segredos**: Alerta no console caso sejam encontrados padrões óbvios de chaves privadas, tokens GitHub (`ghp_...`), chaves AWS (`AKIA...`) ou API keys (`sk-...`).

---

## ⚙️ Configurações

As regras de filtro ficam armazenadas na pasta `config/` ao lado do programa:

| Arquivo | Descrição |
|---|---|
| `config/extensoes.txt` | Extensões permitidas na varredura (ex: `.py`, `.js`, `.ts`, `.md`) |
| `config/ignorar_pastas.txt` | Pastas ignoradas e podadas na busca (ex: `node_modules`, `.git`, `venv`) |
| `config/ignorar_arquivos.txt` | Arquivos ignorados pelo nome exato (ex: `package-lock.json`, `.DS_Store`) |
| `config/ignorar_finais.txt` | Finais de nome ignorados (ex: `.min.js`, `.log`, `-lock.json`) |

Você pode editar esses arquivos diretamente ou através do menu **Editar configurações** dentro do programa (com limpeza automática do terminal e campo de edição pré-preenchido).

---

## 🧪 Testes Automatizados

Para rodar a suíte de testes unitários:

```bash
python -m unittest discover -s tests -v
```

---

## 📂 Estrutura do Projeto

```
joindir/
├── main.py                          # Ponto de entrada
├── app.py                           # Orquestração do fluxo, CLI e telas de resultado
├── scanner.py                       # Varredura eficiente com poda de pastas no disco
├── security.py                      # Proteção de segurança e detecção de segredos
├── content.py                       # Estruturação e otimização do contexto para LLMs
├── config.py                        # Gerenciamento de configurações e fallbacks
├── ui.py                            # Telas interativas no terminal (TUI)
├── config/                          # Arquivos de configuração padrão (.txt)
├── tests/                           # Suíte de testes automatizados
├── site/                            # Landing page do projeto
├── joindir.cmd                      # Script de execução rápida
├── instalar_joindir_no_path.bat     # Instalador no PATH do Windows
└── requirements.txt                 # Dependências (prompt_toolkit, pyperclip)
```
