# Producir videos desde la nube: los seis pasos

No hay que instalar nada en tu computador. Los videos se producen en una
sesión de Claude que corre en la nube de Anthropic, con tu propia cuenta de
Claude, y el motor de video de IA Nomads hace el resto. Esta página se hace
una sola vez; después cada video es abrir una sesión y pedirlo.

Vas a necesitar tres cosas: una cuenta de Claude con plan de pago, una
cuenta de GitHub (gratis) y la llave que te entregó IA Nomads.

## 1 · Un plan de Claude

Entra a [claude.ai](https://claude.ai) y asegúrate de tener un plan Pro,
Max o Team. Las sesiones en la nube vienen con el plan: no hay un cobro
aparte por la máquina, y cada video consume de tu uso mensual de Claude.

## 2 · Una cuenta de GitHub (gratis)

Crea una cuenta en [github.com](https://github.com) si no tienes. No vas a
programar nada: Claude la usa para abrir, en la nube, la carpeta con el
"arrancador" del motor. La cuenta gratuita sirve.

## 3 · Tu repositorio y claude.ai/code

Claude abre cada sesión dentro de un repositorio de tu GitHub. Creas uno
vacío llamado `videos` y le das permiso a Claude. El motor no vive ahí: lo
trae el script del entorno (bloque 2) cada vez que abres una sesión.

1. En [github.com](https://github.com) toca **New repository**. Nombre
   `videos`, marca **Private** y **Add a README file**, y toca **Create
   repository**.
2. Entra a [claude.ai/code](https://claude.ai/code). La primera vez te pide
   conectar GitHub: acepta y autoriza la aplicación de Claude.
3. Cuando GitHub pregunte a qué repositorios puede entrar Claude, elige
   **Only select repositories**, agrega `videos` y guarda.
4. En claude.ai/code escoge `videos` como repositorio.

Si al escoger repositorio no aparece ninguno ("no hay repositorios que
coincidan"), Claude todavía no tiene permiso: abre
`github.com/settings/installations`, toca **Configure** en la fila de
Claude, agrega `videos` en *Repository access*, guarda y recarga.

Si trabajas desde la app de escritorio de Claude, en la pestaña Code crea
el entorno en la opción **Nube**, nunca en **Local**; ahí `videos` se
agrega dentro del mismo formulario del entorno, en *Repositorios*. Una
sesión local corre en tu computador y no usa el motor de la nube.

## 4 · Crear el entorno (pegando tres bloques)

En claude.ai/code, antes de escribir el primer mensaje, hay un selector de
entorno debajo de la caja de texto. Ábrelo, elige **New environment** y
llena el formulario así. Nombre: `Motor de video`.

**Bloque 1 · Red.** En *Network access* elige **Custom**, marca la casilla
que dice incluir la lista de gestores de paquetes (*Also include default
list of common package managers*) y pega esto en *Allowed domains*:

```text
app.ianomads.com
nryqfezguccbmvukqxel.supabase.co
storage.googleapis.com
raw.githubusercontent.com
github.com
```

**Bloque 2 · Script de preparación.** Pega en *Setup script* el contenido
completo del archivo [`nube/setup.sh`](../nube/setup.sh) de este
repositorio (ábrelo en GitHub, botón *Raw*, selecciona todo y copia). Tarda
menos de un minuto: instala ffmpeg y dos librerías de Python, y deja la
marca de que esto es la nube. No instala nada más. Corre la primera vez y
se guarda; vuelve a correr solo cuando cambias el script o los dominios y
cada siete días más o menos, cuando caduca lo guardado. Verlo correr de
nuevo es normal.

Guarda el entorno con **Add environment**.

**Bloque 3 · La llave, como secreto de red.** Vuelve a abrir el entorno
que acabas de crear (ícono de ajustes en su fila), baja a *Network
secrets* y pulsa **Add secret**:

| Campo | Qué poner |
|---|---|
| Name | `Llave del motor de video` |
| Secret type | `Bearer` (el que viene por defecto) |
| Allowed websites | `app.ianomads.com` |
| Custom headers | deja `Authorization` con prefijo `Bearer` y pega en *Value* la llave que te entregó IA Nomads |

Si tu formulario es más corto y solo pide **Host** y **Value** (pasa en
el plan Team cuando tu usuario no es administrador de la organización):
Host `app.ianomads.com`, tipo **Token**, y en Value la llave. Funciona
igual. En el plan Enterprise solo un administrador de la organización
puede agregar el secreto: pídele que lo haga en el entorno, o que cree un
entorno compartido con estos tres bloques.

Pulsa **Add**. La llave queda guardada fuera de la sesión: Claude nunca la
ve, no aparece en ningún archivo y no hay que pegarla en el chat. Si algún
día te dan otra llave, se borra este secreto y se agrega de nuevo (no se
edita).

## 5 · Tu primer video

Abre una sesión nueva en claude.ai/code con el repositorio `videos` y
el entorno `Motor de video`.
Copia el ID del video desde su tarjeta en el Planner y escribe:

> edita este video: `<el id de la tarjeta>`

La sesión revisa sola que todo responde, descarga el motor y hace el video
entero sin preguntarte nada: lo deja en la tarjeta para revisar, y los
cambios se piden desde ahí, todos en una misma ronda.
Desde ahí, la tarjeta en el Planner te dice en qué va; el video terminado
llega a la misma tarjeta, en *Revisar*.

Para saber qué hay listo para producir, basta con preguntarlo en la misma
sesión: "qué videos hay aprobados para producir".

**Si el video lleva material** (fotos del producto, un video de fondo, una
canción, un PDF), se sube a la tarjeta ANTES de pedir la edición:
arrástralo a la sección *Material de apoyo* de la tarjeta en el Planner, o
pega ahí un link de Google Drive. Si no lleva material, no hay que hacer
nada: Claude edita con lo grabado. No arrastres archivos al chat de
Claude: no llegan a la tarjeta.

## 6 · Después: lo que conviene saber

- **Cada sesión es un video.** Al terminar uno, abre otra sesión para el
  siguiente; la lista de la izquierda guarda las anteriores.
- **El material va en la tarjeta, no en el chat.** Si a mitad de camino
  quieres agregar una foto o una canción, súbela al *Material de apoyo* de
  la tarjeta (o pega el link de Drive) y díselo a Claude. Un archivo
  arrastrado al chat no llega a la tarjeta y no entra al video.
- **Después de revisar en la tarjeta, vuelve a la sesión.** Cuando
  envíes las correcciones o apruebes el video, abre la misma sesión de
  ese video y escribe *aplica las correcciones de la tarjeta* (o *ya lo
  aprobé, entrega el final*). Si la sesión seguía encendida las toma sola;
  si la máquina se apagó mientras revisabas, esa frase la despierta. Las
  correcciones se piden todas juntas en una misma ronda.
- **Si la sesión estuvo quieta mucho rato**, la máquina de la nube se
  apaga y la conversación se conserva. Al volver a escribirle, Claude
  revisa si la carpeta del video sigue; si no, la rehace desde la nube de
  IA Nomads y sigue donde iba. No tienes que hacer nada especial.
- **Si algo de la red falla**, la primera línea que escribe la sesión lo
  dice en palabras simples: casi siempre es un dominio que faltó en el
  bloque 1 o el secreto del bloque 3 que no quedó. Se corrige en el
  entorno y se abre una sesión nueva.
- **Cambiar de llave**: borrar el secreto de red y agregarlo de nuevo con
  la llave nueva. Nada más cambia.
