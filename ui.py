"""Telas de navegação por teclado: menus, editor de configurações e o
seletor de arquivos que serão copiados."""
import os
from prompt_toolkit import Application, prompt
from prompt_toolkit.data_structures import Point
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import HSplit, Layout, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.shortcuts import clear

from config import CONFIG_FILES, NORMALIZERS, load_list, normalize_plain, save_list
from scanner import choose_files, choose_folder, load_gitignore_patterns, scan_folder
from tree import render_project_tree


def clear_terminal():
	"""Limpa o terminal de forma segura no Windows e Unix."""
	try:
		clear()
	except Exception:
		os.system("cls" if os.name == "nt" else "clear")


def request_value(title: str = "Novo valor: ", default: str = ""):
	clear_terminal()
	try:
		value = prompt(title, default=default).strip()
	except (EOFError, KeyboardInterrupt):
		return None

	return value or None


def edit_configuration_list(title: str, file_path, normalizer=normalize_plain):
	clear_terminal()
	values = load_list(file_path)
	values.sort(key=str.casefold)
	cursor = 0

	def render_body():
		if not values:
			return "Nenhum valor.\n"

		return "\n".join(
			f"{'→ ' if index == cursor else '  '}{value}"
			for index, value in enumerate(values)
		)

	def render_footer():
		current = values[cursor] if values else "-"
		return (
			f"\n\n{title}: {len(values)} | Atual: {current}\n"
			"--------------------------------\n\n"
			"[↑↓] mover  [A] adicionar  [E] editar  "
			"[Del/Backspace] remover  [Esc] voltar"
		)

	def get_cursor_position():
		return Point(x=0, y=cursor)

	control = FormattedTextControl(
		lambda: render_body() + render_footer(),
		get_cursor_position=get_cursor_position,
	)
	bindings = KeyBindings()

	@bindings.add("up")
	def move_up(event):
		nonlocal cursor
		if cursor > 0:
			cursor -= 1

	@bindings.add("down")
	def move_down(event):
		nonlocal cursor
		if cursor < len(values) - 1:
			cursor += 1

	@bindings.add("a")
	def add_value(event):
		event.app.exit(result="add")

	@bindings.add("e")
	def edit_value(event):
		if values:
			event.app.exit(result="edit")

	@bindings.add("delete")
	@bindings.add("backspace")
	def remove_value(event):
		nonlocal cursor
		if not values:
			return

		values.pop(cursor)
		save_list(file_path, values)
		cursor = min(cursor, max(0, len(values) - 1))

	@bindings.add("escape")
	@bindings.add("c-c")
	def leave_editor(event):
		event.app.exit(result="back")

	app = Application(
		layout=Layout(HSplit([Window(control, always_hide_cursor=True)])),
		key_bindings=bindings,
		full_screen=True,
	)

	while True:
		result = app.run()

		if result == "add":
			value = request_value(title=f"Adicionar em {title}: ")

			if value is not None:
				value = normalizer(value)

				if value:
					values.append(value)
					save_list(file_path, values)
					cursor = values.index(value)

			clear_terminal()
			continue

		if result == "edit":
			current_val = values[cursor] if values else ""
			value = request_value(title=f"Editar em {title}: ", default=current_val)

			if value is not None and values:
				value = normalizer(value)

				if value:
					values[cursor] = value
					save_list(file_path, values)
					cursor = values.index(value)

			clear_terminal()
			continue

		clear_terminal()
		return


def select_menu(options, header: str = "", footer_hint: str = "[↑↓] mover  [Enter] selecionar  [Esc] voltar"):
	"""Menu navegável por setas em tela cheia."""
	clear_terminal()
	cursor = 0

	def render_body():
		return "\n".join(
			f"{'→ ' if index == cursor else '  '}{label}"
			for index, (label, _value) in enumerate(options)
		)

	def render():
		parts = []

		if header:
			parts.append(header)

		parts.append(render_body())
		parts.append("")
		parts.append(footer_hint)
		return "\n".join(parts)

	def get_cursor_position():
		offset = header.count("\n") + 1 if header else 0
		return Point(x=0, y=offset + cursor)

	control = FormattedTextControl(render, get_cursor_position=get_cursor_position)
	bindings = KeyBindings()

	@bindings.add("up")
	def move_up(event):
		nonlocal cursor
		if cursor > 0:
			cursor -= 1

	@bindings.add("down")
	def move_down(event):
		nonlocal cursor
		if cursor < len(options) - 1:
			cursor += 1

	@bindings.add("enter")
	def confirm(event):
		event.app.exit(result=options[cursor][1])

	@bindings.add("escape")
	@bindings.add("c-c")
	def cancel(event):
		event.app.exit(result=None)

	app = Application(
		layout=Layout(HSplit([Window(control, always_hide_cursor=True)])),
		key_bindings=bindings,
		full_screen=True,
	)

	res = app.run()
	clear_terminal()
	return res


def edit_configurations():
	config_map = {
		"extensions": ("Extensões", CONFIG_FILES["extensions"], NORMALIZERS["extensions"]),
		"ignored_folders": ("Pastas ignoradas", CONFIG_FILES["ignored_folders"], NORMALIZERS["ignored_folders"]),
		"ignored_suffixes": ("Finais ignorados", CONFIG_FILES["ignored_suffixes"], NORMALIZERS["ignored_suffixes"]),
		"ignored_files": ("Arquivos ignorados (nome exato)", CONFIG_FILES["ignored_files"], NORMALIZERS["ignored_files"]),
	}
	menu_options = [(label, key) for key, (label, _path, _norm) in config_map.items()]

	while True:
		choice = select_menu(menu_options, header="Editar configurações\n")

		if choice is None:
			return

		title, file_path, normalizer = config_map[choice]
		edit_configuration_list(title, file_path, normalizer)


def file_interface(files, known_files, configuration, file_bases, sensitive_files=None, extra_context=None):
	clear_terminal()
	cursor = 0
	extra_context = extra_context if extra_context is not None else []

	def selection_items():
		items = [("file", file_path, str(file_path)) for file_path in files]
		items.extend(
			("tree", tree, f"Montagem de \u00e1rvore para pasta {tree['name']}")
			for tree in extra_context
		)
		return items

	def render_body():
		items = selection_items()
		if not items:
			return "Nenhum arquivo ou \u00e1rvore selecionada.\n"
		return "\n".join(
			f"{'→ ' if index == cursor else '  '}{label}"
			for index, (_kind, _value, label) in enumerate(items)
		)

	def render_header():
		items = selection_items()
		current = items[cursor][2] if items and cursor < len(items) else "-"
		return (
			f"Itens: {len(items)} | Atual: {current}\n"
			"[??] mover  [Del/Backspace] remover  "
			"[A] adicionar pasta  [F] adicionar arquivo  [T] adicionar \u00e1rvore  [Enter] confirmar  [Esc] sair"
			"\n\n"
		)

	def get_cursor_position():
		return Point(x=0, y=3 + cursor)

	control = FormattedTextControl(
		lambda: render_header() + render_body(),
		get_cursor_position=get_cursor_position,
	)
	bindings = KeyBindings()

	@bindings.add("up")
	def move_up(event):
		nonlocal cursor
		if cursor > 0:
			cursor -= 1

	@bindings.add("down")
	def move_down(event):
		nonlocal cursor
		if cursor < len(selection_items()) - 1:
			cursor += 1

	@bindings.add("delete")
	@bindings.add("backspace")
	def remove_item(event):
		nonlocal cursor
		items = selection_items()
		if not items:
			return
		kind, value, _label = items[cursor]
		if kind == "file":
			files.remove(value)
		else:
			extra_context.remove(value)
		cursor = min(cursor, max(0, len(selection_items()) - 1))

	@bindings.add("a")
	def add_folder(event):
		event.app.exit(result="add")

	@bindings.add("f")
	def add_file(event):
		event.app.exit(result="add_file")

	@bindings.add("t")
	def add_tree(event):
		event.app.exit(result="tree")

	@bindings.add("enter")
	def confirm(event):
		event.app.exit(result="ok")

	@bindings.add("escape")
	@bindings.add("c-c")
	def cancel(event):
		event.app.exit(result="cancel")

	app = Application(
		layout=Layout(HSplit([Window(control, always_hide_cursor=True)])),
		key_bindings=bindings,
		full_screen=True,
	)

	while True:
		result = app.run()

		if result == "add":
			folder = choose_folder()
			if folder:
				gitignore_patterns = load_gitignore_patterns(folder)
				new_files = scan_folder(
					folder, known_files, configuration, gitignore_patterns,
					file_bases, sensitive_files=sensitive_files,
				)
				files.extend(new_files)
				files.sort(key=lambda item: str(item).casefold())
			clear_terminal()
			continue

		if result == "tree":
			tree_folder = choose_folder()
			if tree_folder:
				tree_text = render_project_tree(tree_folder, configuration)
				tree_body = tree_text.split("\n", 2)
				tree_contents = tree_body[2] if len(tree_body) > 2 else ""
				extra_context.append({
					"name": tree_folder.name,
					"text": f"Tree {tree_folder.name}\n{tree_contents}",
				})
				clear_terminal()
				print(f"\u00e1rvore da pasta '{tree_folder}' adicionada ao conte?do central.")
			clear_terminal()
			continue

		if result == "add_file":
			selected_files = choose_files()
			for file_path in selected_files:
				file_path = file_path.resolve()
				if file_path in known_files:
					continue
				known_files.add(file_path)
				files.append(file_path)
				file_bases[file_path] = file_path.parent
			files.sort(key=lambda item: str(item).casefold())
			clear_terminal()
			continue

		clear_terminal()
		return result
