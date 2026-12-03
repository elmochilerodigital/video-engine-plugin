---
name: video-engine
description: Produce videos verticales 9:16 de marca (anuncios, redes) con el motor de video de IA Nomads — jala el motor y la marca frescos desde la nube y compone el proyecto Remotion. El footage entra de dos formas: un archivo local, o un video ya aprobado en la app identificado por su ID (la tarjeta del Planner lo lleva). Úsalo SIEMPRE que se pida crear, editar, montar o producir un video/anuncio/reel de una marca montada sobre este sistema; cuando llegue un ID de video para editar o producir ("edita este video: <id>"); cuando se pregunte qué videos hay aprobados o pendientes por producir; cuando se pida agregar motion graphics, captions, zooms o SFX a un footage de esa marca; o cuando alguien diga "iniciemos" o "sigamos el entrenamiento de <marca>" (el modo entrenamiento del motor).
---

# Video Engine — bootstrap del cliente

Este plugin es SOLO el arranque: **el cerebro completo (flujo, criterio,
reglas, scripts) vive en el MOTOR**, que se descarga fresco de la nube en
cada video. Nada del proceso se decide aquí — así los arreglos y mejoras
llegan solos, sin reinstalar este plugin. (El plugin además se
auto-actualiza al jalar el motor.)

La persona del otro lado sabe de video, no de terminales: **los tres pasos
de abajo los corre la sesión**, no ella. A ella solo se le pide lo que la
sesión no puede resolver (su llave, y la contraseña del Mac si falta
Homebrew).

## Sesión en la nube (sin nada instalado en el computador de la persona)

La forma normal de producir desde 2026-10: una sesión de Claude Code en la
nube de Anthropic (claude.ai/code, o la app de Claude con "Cloud"), abierta
sobre este repositorio, en un entorno que la persona creó una vez siguiendo
`docs/onboarding-nube.md`. **Cómo se reconoce** (cualquiera de las dos):

```bash
[ "$CLAUDE_CODE_REMOTE" = true ] || [ -f /etc/ia-nomads/nube ]
```

En esa sesión **cambian tres cosas y nada más**:

- **No se prepara la máquina**: `preparar.sh` no se corre. El script de
  preparación del entorno (`nube/setup.sh`) ya dejó ffmpeg, Pillow y
  numpy; node y python3 vienen con la VM. No se instala whisper, ni
  Remotion, ni Chrome: lo que pinta corre en la nube de IA Nomads.
- **No se pide la llave ni se guarda**: vive como *secreto de red* del
  entorno y el proxy de Anthropic la adjunta a cada petición al gateway.
  No existe `~/.ia-nomads/config`, no se crea, y nunca se le pide a la
  persona que pegue una llave en el chat. Los scripts lo saben solos.
- **El footage entra solo por ID de tarjeta** ("edita este video: <id>",
  o la bandeja con `produccion.sh`): no hay archivos en este computador.
  El video se sube a la tarjeta desde la app o desde el conector. La
  transcripción sale de las palabras con tiempos que la tarjeta ya tiene.
  El material de apoyo (fotos, video de fondo, canción, PDF) también vive
  en la tarjeta: el motor lo baja solo. **No se pregunta por material**:
  "edita este video" se edita con lo que tenga la tarjeta. Solo si la
  persona dice que quiere agregar material se le explica cómo: a la
  sección *Material de apoyo* de la tarjeta en el Planner o un link de
  Drive pegado ahí; nunca arrastrando archivos a este chat, que no llegan.

Los pasos de la sesión en la nube, en este orden y sin preguntar nada:

```bash
PLUGIN="$(cd "$(dirname "$(find ~/.claude/skills/video-engine . -maxdepth 1 -name SKILL.md 2>/dev/null | head -1)")" && pwd)"
bash "$PLUGIN/scripts/diagnostico.sh"            # una línea: ¿el gateway responde 200?
bash "$PLUGIN/scripts/pull-engine.sh" stable     # el motor fresco en ~/.ia-nomads/engine
```

(`PLUGIN` es la carpeta de este SKILL.md: la del skill clonado por el
script de preparación, o el repositorio de la sesión.) Si el diagnóstico
no da 200, no se sigue: se le dice a la persona en palabras simples lo
que la línea indica (dominio no permitido, secreto de red que no llegó o
llave que no vale) y que lo revise en su entorno de claude.ai/code. Con
200, el proceso completo lo dicta el motor: **leer
`~/.ia-nomads/engine/SKILL.md` y seguirlo**, igual que en el Paso 2 de
abajo. La carpeta de trabajo de cada pieza va en `~/videos/<pieza>`.

**Si la carpeta de trabajo desapareció** (la conversación sigue pero
`~/videos/<pieza>` ya no existe: la VM de la sesión se recicló por
inactividad): primero `pull-engine.sh` de nuevo (el motor también se fue) y
después el motor la rehace desde la nube de IA Nomads:

```bash
bash ~/.ia-nomads/engine/scripts/reanudar.sh <post_id> --proyecto ~/videos/<pieza>
```

Solo cuando la carpeta NO existe; si existe, se sigue donde iba. Lo que
dice ese script al terminar indica si el diseño volvió entero o si hay que
diseñar de nuevo.

En la nube no aplica nada de lo que sigue sobre Homebrew o la llave en
`~/.ia-nomads/config`: eso es para un Mac del equipo.

## Windows: no se prepara el computador

Si esta sesión corre en Windows, no se instala nada y no se intenta correr
el motor aquí. A la persona se le dice, en palabras simples, que en Windows
el video se hace en una sesión en la nube y se le acompaña con los pasos de
`docs/onboarding-nube.md` (crear el entorno una vez y pedir el video por el
ID de la tarjeta). Nunca se le propone instalar un Linux, una máquina
virtual ni ningún otro sistema en su computador.

## Paso 0 · Preparar la máquina (la sesión lo corre, una vez)

(Solo en el computador de la persona; en una sesión en la nube este paso y
el siguiente no existen: ver arriba.)

```bash
bash ~/.claude/skills/video-engine/scripts/preparar.sh
```

Instala lo que falte (node, ffmpeg, whisper-cpp, python3 con Pillow y
numpy; en Linux además las librerías que Chrome headless necesita). Los
códigos de salida:

- **0**: la máquina está lista.
- **2**: falta algo que pide contraseña (Homebrew, o en Linux las
  librerías con `sudo apt-get`). Se le pasa a la persona el comando EXACTO
  que el script imprime para que lo pegue en su terminal, y se vuelve a
  correr `preparar.sh`, que sigue desde donde quedó.
- **3**: es Windows. Aquí no se instala nada: se trabaja en una sesión en
  la nube (`docs/onboarding-nube.md`). No se sigue con los pasos de abajo.

Las herramientas de render (Remotion) no van aquí: el motor las instala
solo en el primer paso que corra en esta máquina.

## Paso 1 · Asegurar la llave (una vez por máquina)

El skill necesita la llave que IA Nomads le dio a la persona en
`~/.ia-nomads/config`. Se guarda **con el nombre de la marca**, siempre:

```bash
grep -q '^ENGINE_SECRET_[A-Z0-9_]*=' ~/.ia-nomads/config 2>/dev/null && echo "ok" || echo "falta"
```

Si falta, pedírsela ("pégame la llave que te dio IA Nomads para <marca>")
y guardarla. `<MARCA>` va en MAYÚSCULAS, sin espacios, guiones → `_`:

```bash
mkdir -p ~/.ia-nomads
printf 'ENGINE_SECRET_<MARCA>=%s\n' "<llave>" >> ~/.ia-nomads/config
chmod 600 ~/.ia-nomads/config
```

Con una sola marca en la máquina los scripts la usan solos. Con varias,
se elige con `--client <marca>`; sin default a propósito: si una
operación no especifica marca, FALLA con mensaje claro y se pregunta —
**el sistema nunca adivina la marca**. Antes de componer, confirmar
siempre con cuál se trabaja. (`ENGINE_SECRET=` a secas, sin nombre, sigue
valiendo en máquinas viejas de una sola marca.)

## Paso 2 · Jalar el motor y seguir SUS instrucciones

```bash
bash ~/.claude/skills/video-engine/scripts/pull-engine.sh stable --client <marca>
```

A partir de aquí, **el proceso completo lo dicta el motor**:
**leer `~/.ia-nomads/engine/SKILL.md` y seguirlo** — el flujo, los scripts
(`~/.ia-nomads/engine/scripts/`), la doctrina y los formatos viven allá y
llegan frescos en cada descarga. Si la frase fue "iniciemos" o "sigamos el
entrenamiento de <marca>", ANTES de abrir esa puerta y de ofrecer nada del
entrenamiento se corre:

```bash
bash ~/.ia-nomads/engine/scripts/puede-entrenar.sh --client <marca>
```

Entrenar formatos es del equipo de IA Nomads, por persona con permiso; la
llave de la cuenta de un cliente nunca pasa. Con **código 0** la puerta es
`~/.ia-nomads/engine/ENTRENAMIENTO.md`. Con cualquier otro código no se
ofrece ni se describe el entrenamiento: se le dice a la persona el mensaje
que imprime el script, en palabras simples, y se le ofrece producir sus
videos con el flujo normal.

## Notas

- **El material no se pregunta.** En cualquier máquina, "edita este
  video" se edita con lo que tenga la tarjeta (el motor baja su material
  de apoyo solo). Solo si la persona dice que quiere agregar material se
  le explica cómo: *Material de apoyo* de la tarjeta en el Planner, un
  link de Drive pegado ahí, o, si la sesión corre en su computador, una
  carpeta junto al footage. Los archivos arrastrados al chat no llegan a
  la tarjeta.

- **Sesiones guardadas en el OS:** si una llave de la máquina es de una
  persona del equipo que entrena formatos, `pull-engine.sh` deja puesto un
  hook (`scripts/sesiones.py`) que guarda en el OS las sesiones del motor
  de esta máquina para mejorar el sistema. La llave de la cuenta de un
  cliente nunca lo activa. Cuando el script lo imprime, se le dice a la
  persona con esas palabras, siempre, antes de seguir.
- La llave de una PERSONA hereda sus permisos en la app y se revoca sola;
  la llave de la CUENTA (`api_secret`) puede todo lo que la cuenta
  contrata. Revocar cualquiera en la nube corta esa máquina de todo.
- Este plugin se instala como **carpeta** en `~/.claude/skills/video-engine/`
  (clonando este repo ahí) y se auto-actualiza en cada `pull-engine`.
- **Diagnóstico en una línea** (en cualquier máquina):
  `bash ~/.claude/skills/video-engine/scripts/diagnostico.sh` dice si el
  gateway responde 200 desde esta sesión y por dónde llegó la llave.
- **Regla de fuego (innegociable):** plugin y motor son conocimiento 100%
  GENÉRICO — nunca nombrar una marca, cliente o persona en su código, docs
  ni commits. Lo que tenga nombre de marca vive en su brand pack.
