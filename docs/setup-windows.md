# Instalación en Windows

Los scripts del proyecto son de bash. En Windows hay dos caminos; **el recomendado es WSL2**,
porque es el mismo entorno que CI (Ubuntu) y Docker Desktop ya lo usa por debajo.

## Opción A (recomendada): WSL2 + Ubuntu

1. En PowerShell como administrador: `wsl --install -d Ubuntu`, y reinicia.
2. Abre «Ubuntu» e instala [Homebrew en Linux](https://docs.brew.sh/Homebrew-on-Linux).
3. Las mismas herramientas que en macOS:
   `brew install go-task uv gitleaks shellcheck jq gh node`
4. Clona el repo **dentro de WSL** (`~/proyectos/…`, no en `/mnt/c/…`: es mucho más lento).
5. `gh auth login`, después `task setup` y `task check`.

Editor: VS Code con la extensión «WSL» (`code .` desde Ubuntu).

## Opción B: Windows nativo con Git Bash

1. En PowerShell:
   ```
   winget install Git.Git Task.Task astral-sh.uv jqlang.jq Gitleaks.Gitleaks koalaman.shellcheck GitHub.cli OpenJS.NodeJS.LTS
   ```
2. Usa siempre la terminal **Git Bash** para `task`: los scripts necesitan `bash` en el PATH.
   `winget` viene instalado en Windows 10 (1809+) y 11; si no aparece, instala «App Installer» desde la Microsoft Store.
3. `gh auth login`, después `task setup` y `task check`.

## Qué ya está resuelto en el repo

- `.gitattributes` fuerza finales de línea LF: con CRLF, bash falla en los scripts.
- El `Taskfile.yml` llama a los scripts con `bash scripts/…`, sin depender del bit de ejecución.
- Los hooks de git funcionan con el bash que trae Git for Windows.

## Pendiente de comprobar `[⚠️ UNVERIFIED]`

- `agy` (Antigravity) en Windows: `agy --version` en la terminal que uses; si no responde,
  pruébalo dentro de WSL.
- Si algo falla, abre una issue con la etiqueta `bug` y la salida del comando.
