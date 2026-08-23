const root = document.documentElement;
  const themeToggle = document.getElementById("themeToggle");
  const themeIcon = document.getElementById("themeIcon");
  const themeLabel = document.getElementById("themeLabel");
  const typedCommand = document.getElementById("typedCommand");

  // Theme preference is stored only in localStorage.
  // No cookies or tracking are used.
  const savedTheme = localStorage.getItem("joindir-theme");

  if (savedTheme === "dark" || savedTheme === "light") {
    root.dataset.theme = savedTheme;
  } else {
    root.dataset.theme =
      window.matchMedia("(prefers-color-scheme: dark)").matches
        ? "dark"
        : "light";
  }

  function updateThemeButton() {
    const isDark = root.dataset.theme === "dark";
    themeIcon.textContent = isDark ? "☀" : "☾";
    themeLabel.textContent = isDark ? "Claro" : "Escuro";
    themeToggle.setAttribute(
      "aria-label",
      isDark ? "Ativar tema claro" : "Ativar tema escuro"
    );
  }

  updateThemeButton();

  themeToggle.addEventListener("click", () => {
    const nextTheme = root.dataset.theme === "dark" ? "light" : "dark";
    root.dataset.theme = nextTheme;
    localStorage.setItem("joindir-theme", nextTheme);
    updateThemeButton();
  });

  // Small terminal typing effect.
  const command = "joindir . --optimized --output context.txt";
  let index = 0;

  function typeCommand() {
    if (index <= command.length) {
      typedCommand.textContent = command.slice(0, index);
      index += 1;
      window.setTimeout(typeCommand, 45);
    }
  }

  window.setTimeout(typeCommand, 500);