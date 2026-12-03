# Plugin del motor de video: reglas para todo agente

Este repo es el instalador y el skill que preparan un computador para el
motor. Lo bajan las maquinas de los clientes desde `main` en GitHub, asi
que cada push a main es un release.

- Dueño: Claude. Codex puede trabajar aqui, pero antes de tocar algo lo
  anota en `EN-CURSO.md` del repo de la web y le avisa a Carlos.
- Al empezar cada tarea: `git pull` en tu carpeta; antes de cada push,
  `git pull --rebase`.
- Carpetas: Claude en `~/Development/video-engine-plugin`, Codex en
  `~/Development/video-engine-plugin-codex`. Nadie entra a la del otro.
- Lee `SKILL.md` y `README.md` antes de tocar nada.
- En el computador de un cliente no se instala nada: produce en la nube.
  El instalador de Windows se retiro el 2026-12-03 (decision de Carlos) y
  no se vuelve a proponer instalar un Linux ni otro sistema en la maquina
  de nadie. `windows/desinstalar.ps1` queda solo para limpiar los que se
  prepararon antes.
- El skill instalado en este Mac (`~/.claude/skills/video-engine`) es un
  clon de este repo: tras un push, `git pull` ahi para tenerlo al dia.
- Las reglas compartidas de la casa estan en `AGENTS.md` del repo de la
  web (`ia-nomads-tools`).
- Commits con carlos@ianomads.com, en español, sin nombrar cuentas.
