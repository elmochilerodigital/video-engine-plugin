# Recortes de testimonio · el método

Una marca graba videos largos con personas que ya usaron lo que vende. De
cada video salen clips en bruto que se entienden solos. Este documento es
el método para elegirlos y cortarlos. Vale para cualquier marca: lo que es
de una marca (qué busca, a quién le habla, qué no puede decir) llega en su
**criterio de testimonios**, un brief de su ADN de Marca que se lee en cada
corrida.

Se lee completo antes de cortar y se sigue en orden. Aquí "llamada" es el
video largo, tenga la forma que tenga.

## Qué regla vive aquí y cuál no

Una regla entra a este método solo si pasa esta prueba: **vale para el
testimonio de cualquier marca, de cualquier rubro, en cualquier forma**. Si
no la pasa, no va aquí.

| La regla… | Dónde vive |
|---|---|
| Vale para cualquier marca y cualquier testimonio | En este método, sin condición |
| Vale para cualquier marca, pero solo en una forma de video | En este método, con su condición escrita: **[Solo en conversación]** |
| Es de una marca (sus tipos de clip, sus límites, sus palabras, sus etapas) | En su criterio o en el brief de su producto. Nunca aquí |

Un testimonio llega en una de dos formas, y lo primero que se decide al
leerlo es cuál:

- **Conversación:** alguien entrevista o conversa con quien da el
  testimonio. Hay más de una voz.
- **Una sola persona:** quien da el testimonio habla a cámara, sin nadie
  que pregunte. Hay una voz.

Las reglas marcadas **[Solo en conversación]** se saltan completas cuando
habla una sola persona: no se buscan voces que quitar, ni preguntas, ni
frases de quien entrevista. Todo lo demás aplica igual en las dos formas.
Si al escribir o corregir este método una regla nombra a una marca, un
rubro o un caso, está en el lugar equivocado.

## Qué hace el skill y qué no

- **Hace:** lee la transcripción, decide los clips, fija cada entrada y cada
  salida, escribe la ficha de cada clip, manda el plan y verifica lo que la
  nube cortó.
- **No hace:** no edita (subtítulos, música, gráficos, zooms y llamado a la
  acción son de la edición), no publica nada, no arma páginas de aprobación,
  no usa Drive. Los clips aparecen en el módulo Testimonios de la app y ahí
  la persona decide qué editar, qué mandar a Instant Cut y qué descartar.
- **Nada se instala ni se procesa en esta máquina.** La nube transcribe y
  corta. Aquí solo corre `scripts/testimonio.py` (python3 estándar). Nunca
  ffmpeg ni whisper.

`T` en los ejemplos es `python3 "$PLUGIN/scripts/testimonio.py"`. La carpeta
de trabajo de cada llamada es `~/testimonios/<id>/`.

## Quién manda

De mayor a menor. Lo de arriba nunca cede ante lo de abajo.

1. **Banderas rojas y topes duros.** Los topes y exclusiones de la guía,
   las banderas de la marca («Qué no debe salir nunca», en su criterio) y las genéricas de
   este método. No los cruza una idea propia ni una instrucción dicha en el
   chat.
2. **Lo que la persona pide al encargar el corte** ("solo momentos donde
   hable de X", "hazme tres"). Manda sobre el criterio y sobre el método por
   defecto.
3. **La guía de esa llamada** (`guia.md`), si la hay: sus ventanas, su
   montaje y su numeración.
4. **El criterio de testimonios de la marca** (`criterio.md`).
5. **Este método**, para todo lo que el criterio no diga. Una sección vacía
   del criterio se cubre con el método por defecto y se le dice a la persona
   al cerrar.

Una bandera roja solo cede ante la propia guía: si la guía pide una ventana
que contiene una, la versión `criterio` sigue la guía, lo advierte en
`cuidados`, y la versión `propuesta` muestra la alternativa (ver "Los dos
modos").

El ADN (`adn.md`) no decide cortes. Sirve para entender a quién le habla la
marca, con qué palabras y qué promete, y para escribir títulos y ganchos en
su voz.

El brief del producto (`producto.md`) llega cuando el criterio está asociado
a un producto o servicio: esos testimonios hablan de él. De ahí salen el
público de cada clip, la promesa y el método (qué cuenta como evidencia) y
su diccionario (cómo se escriben los nombres y términos que la transcripción
suele fallar). Tampoco decide cortes: le da contexto al criterio. Sin
`producto.md`, todo eso se lee del ADN.

## Qué es un buen clip

Una pieza independiente que se entiende sin haber visto la llamada.

- **Fórmula:** una inquietud, una escena o un ejemplo concreto, y un
  aprendizaje. La combinación más fuerte es problema, ayuda, acción,
  aprendizaje.
- **Una sola duda por clip.** No se traslada una ronda entera de preguntas
  ni se intenta contar toda la historia.
- **Cierra la idea.** Termina en una frase de la persona que deja el
  aprendizaje completo, sin forzar una recomendación comercial.
- **Escena antes que opinión.** Vale más cuando la persona cuenta qué hizo,
  qué recibió o qué cambió (con hora, lugar, cifra o frase textual) que
  cuando opina en general.
- **Tiene carne.** Si lo elegido no alcanza la duración mínima, le falta el
  ejemplo concreto. Se busca en la misma zona; si no existe, la pieza es
  débil y no se entrega.
- **Duración en bruto: 25 a 55 s. Ideal: 35 a 50 s.** El video terminado no
  pasa de 60 s contando la apertura y el cierre que pone la edición. La
  marca puede cambiar el rango en su criterio (una sección «Duración y cantidad», si la trae); entonces se
  usa el suyo (`--min` y `--max` al validar y al enviar). El rango es del
  método y salirse de él es un aviso local. El servidor acepta cualquier
  clip de 8 a 90 s, así que el rango de una marca tiene que caber ahí.
- **Un episodio de más de un minuto no sale como un corte continuo.** Se
  monta con sus frases en orden o se divide en partes.

## Paso 1 · Contexto

```bash
T contexto <id>
```

Baja `criterio.md`, `producto.md` (si el criterio tiene producto), `adn.md`,
`guia.md` (si hay), `frases.txt`,
`palabras.json`, `silencios.json` y `contexto.json`, y resume qué llegó. De
ese resumen salen tres decisiones:

- **No hay criterio:** se corta con el método por defecto. Se le dice a la
  persona al empezar y al cerrar, y se le sugiere crear el brief "Criterio
  de testimonios" en ADN de Marca para que los próximos cortes salgan con
  su voz y sus límites.
- **Hay guía:** la versión `criterio` corta exactamente lo que dice la guía
  (ver "Los dos modos").
- **La llamada ya tiene clips:** se le pregunta a la persona si se rehacen
  todos (`--modo reemplazar`, que borra los que no tienen tarjeta) o si se
  suman o corrigen algunos (`--modo agregar`). No se reemplaza sin un sí.

Si `contexto` falla, su línea dice la causa y qué hacer. No se sigue sin
transcripción.

## Paso 2 · Leer el criterio, el producto, el ADN y la guía

Completos, antes de abrir la transcripción. El criterio es corto a propósito:
solo dice lo que nadie más puede saber. Trae tres secciones (cualquiera
puede venir vacía):

| Sección | Para qué se usa |
|---|---|
| Cómo son estas llamadas | Saber si es una conversación o una sola persona hablando, quién es quién y de qué se habla |
| Qué clips quieres sacar | Los tipos de clip de la marca, del más al menos importante, y qué tiene que pasar en cada uno. Reemplazan a los tres por defecto y son también las lentes con las que se recorre la llamada |
| Qué no debe salir nunca | Banderas rojas y topes de la marca, y lo que no se le puede acreditar. Se suman a los genéricos |

Todo lo demás (públicos, promesa y evidencia, títulos y ganchos, duración y
cantidad, voces, palabras difíciles) sale del brief del producto, del ADN o
de este método por defecto.

**Criterios escritos antes.** Un criterio viejo puede traer además otras
secciones con su nombre: «Para quién es cada clip», «Método o promesa de la
marca y qué cuenta como evidencia», «Reglas de títulos y ganchos», «Duración
y cantidad», «Voces», «Palabras que la transcripción suele fallar»,
«Momentos a rastrear», «Atribución» o «Qué hace mejor a un testimonio». Si
vienen, mandan sobre el producto, el ADN y este método en lo que dicen. Las
secciones se reconocen por su nombre, no por su número.

## Paso 3 · Mapa de la llamada

Se lee `frases.txt` **entero**, de principio a fin, por partes si es largo.
No se muestrea ni se busca por palabras clave: los mejores momentos casi
nunca nombran a la marca. Cada línea es `[HH:MM:SS.cc] V0: texto`.

Mientras se lee se escribe `~/testimonios/<id>/mapa.md` con tres cosas,
**antes de elegir nada**:

1. **Qué forma tiene y quién es quién.** Si es una conversación o una sola
   persona hablando. **[Solo en conversación]** qué voz es la de quien
   entrevista y cuál la de quien da el testimonio (por lo que dicen, no por
   el número de la voz).
2. **Zonas excluidas**, con sus minutos y el motivo. Primero se marca lo
   que no entra, para no enamorarse de un pasaje prohibido.
3. **Momentos**, con sus minutos, por cada lente del criterio («Qué clips quieres sacar», y «Momentos a rastrear» si el criterio la trae).
   Si la marca no las define, se usan estas ocho:

| # | Lente | Qué se busca | Cómo se usa |
|---|---|---|---|
| 1 | Inquietud de apertura | Una pregunta o una frase que sirva de gancho, la haga quien entrevista o la diga la propia persona | Reemplaza los saludos. Puede ir como texto en pantalla |
| 2 | Punto de partida | Quién era la persona antes y por qué buscó algo | Identificación |
| 3 | Episodio central | La dificultad real | Da contexto. Si pasa de un minuto, se monta o se divide |
| 4 | Preparación y acción | Lo que la marca le dio y lo que la persona hizo con eso | Es el material más fuerte |
| 5 | Resultados y dificultades | Cómo le fue después | Se cuenta como experiencia personal. Los planes se dejan como planes |
| 6 | Enseñanza | Una respuesta útil a una duda del público | Una duda por clip |
| 7 | Perspectiva final | Para qué quiere lo que logró, sus metas | Sirve de cierre |
| 8 | Invitación | Casi nunca está | El llamado a la acción lo pone la edición, no el corte |

No tienen que estar todas ni en orden. Si la marca tiene un método con
etapas (en `producto.md` o en el criterio), una etapa se marca **solo** donde la persona dice
explícitamente que recibió eso. Una llamada no tiene que probar todas las
etapas: forzarlo convierte suposiciones en testimonios.

## Paso 4 · Elegir

Sobre el mapa se eligen las candidatas, cada una con su ventana aproximada,
su tipo y su público. Los tipos los define la marca («Qué clips quieres sacar»). Si no los
define, son estos tres, en este orden de prioridad:

| Prioridad | Tipo | Qué tiene que pasar en el clip |
|---|---|---|
| 1 | **evidencia** | La persona dice qué le dio la marca y qué hizo con eso |
| 2 | **identificación** | Alguien como el público se pregunta si esto es para ella o para él |
| 3 | **utilidad** | Responde una duda concreta con su propia experiencia |

Cada clip lleva **un** público (los del brief del producto, `producto.md`, o los que nombre el criterio). Por defecto hay dos: **audiencia
potencial** (apenas lo considera, no conoce bien el tema, se pregunta si
encaja con su vida) y **audiencia informada** (ya averigua cómo hacerlo y
busca la respuesta a una duda concreta). La reacción que se busca es que
quien mira pase de una inquietud general a una pregunta sobre su propio
caso.

Por cada candidata se pasa la **atribución** y las **banderas rojas** (más
abajo) antes de gastar tiempo en sus cortes.

**Cantidad:** lo normal son 6 a 9 clips por llamada, salvo que la marca o
la persona digan otra cosa. Las piezas débiles no se rellenan: si la
llamada da cuatro buenas, se entregan cuatro y se dice.

## Paso 5 · Fijar los cortes

Los tiempos de la transcripción no bastan: suelen pegarle a una palabra la
pausa de antes o la de después. El corte se pone en el **silencio medido**
sobre el audio. Por cada tramo:

```bash
T palabras <id> 30:10 31:00     # qué se dice, palabra por palabra, con voz y silencios
T ajustar  <id> 30:15.9 30:54   # la entrada y la salida exactas de ese tramo
```

`palabras` muestra cada palabra con su segundo exacto, su voz y los
silencios que hay entre ellas. Ahí se ve dónde empieza y termina cada
frase, dónde habla la otra voz y dónde hay una traba.

`ajustar` recibe un inicio y un fin aproximados (basta que queden dentro de
la primera y de la última palabra que se quieren) y devuelve el tramo
exacto: la entrada 80 ms antes de la primera palabra, dentro del silencio
que la precede, y la salida 150 ms después de la última, dentro del
silencio que la sigue. Nunca dentro de una palabra. La línea `Para el plan`
es lo que se copia a `tramos`.

Si `ajustar` avisa que no hay pausa entre dos palabras (pasa mucho: la
gente habla de corrido y una guía puede pedir justo ese borde), corre el
borde 200 ms hacia la palabra vecina para no comerse la que se quiere. El
tiempo que da la transcripción llega tarde al arranque real de una palabra
pegada a otra. Ese borde se acepta y se mira en la verificación: si se coló
la palabra vecina sale como "sobra", y entonces se mueve a la frase de al
lado que sí tenga pausa. Sin guía, se prefiere desde el principio una frase
que empiece y termine en pausa.

Los tiempos aproximados que se le dan a `ajustar` no tienen que acertar el
centro de la palabra: si el inicio o el fin cae dentro de una palabra, la
toma entera.

### Reglas de corte

1. **Cada frase entra y sale completa.** Nunca a mitad de palabra ni de
   frase.
2. **Aire:** unos 80 ms antes de la primera palabra y unos 150 ms después
   de la última. Lo pone `ajustar`.
3. **Montaje en el orden original.** Un clip puede armarse con varios
   tramos, siempre en el orden en que se dijeron. El relato nunca se
   reordena (el servidor rechaza tramos desordenados). Abrir en frío con
   una frase que está más adelante es una sugerencia para la edición y va
   escrita en `gancho`, no en los tramos.
4. **Se quitan** esperas, repeticiones y trabas al hablar ("tengo, tengo",
   "a la oficina, perdón, a la casa"), partiendo el tramo en dos.
5. **[Solo en conversación] La voz de quien entrevista.** Sus
   interrupciones y sus comentarios se quitan siempre. Su **pregunta se
   deja cuando el clip gana con ella**: le da el contexto que la respuesta
   necesita o sirve de gancho. Se quita cuando la respuesta se entiende
   sola; entonces un texto en pantalla puede hacer de pregunta, y se
   sugiere en `gancho`. Cuando esa voz se queda, se anota en `cuidados`
   cuál es y por qué. Si el criterio trae una sección «Voces», manda sobre
   esto.
6. **Se conservan las frases que equilibran** ("no todos los casos son
   iguales", "igual hubo problemas"). Si el clip toca tiempos, cifras o
   resultados y no hay frase que equilibre, `cuidados` pide el texto en
   pantalla que lo aclare, con lo que diga el criterio de la marca.
7. **Topes duros.** Cuando una zona está excluida, el corte para antes
   aunque la idea siga: en la última pausa anterior al tope.
8. **Dos tramos nunca se pisan.** Si se pisan, el segundo empieza donde
   termina el primero.
9. **Cada clip se verifica** contra su nueva transcripción (paso 8). Sin
   eso no se da por entregado.

## Paso 6 · El plan

Se escribe `~/testimonios/<id>/plan.json` con la forma de
`recortes/plan-ejemplo.json`. Cada clip es una ficha con estos campos:

| Campo | Qué lleva |
|---|---|
| `n` | Número de la pieza, en el orden de entrega. El mismo en sus dos versiones |
| `version` | `criterio` o `propuesta` (ver "Los dos modos") |
| `titulo` | Título descriptivo de lo que pasa en el clip. No es un gancho |
| `tipo` | Texto libre, hasta 80 caracteres. Uno de los tipos de la marca, con el nombre que usa su criterio. Sin criterio: `evidencia`, `identificación` o `utilidad` |
| `publico` | Texto libre, hasta 120 caracteres. Uno de los públicos de la marca, con su nombre. Sin criterio: `audiencia potencial` o `audiencia informada` |
| `duda` | La pregunta del público que el clip responde. Una sola |
| `gancho` | Texto editorial sugerido para abrir. **No es una cita** y no va entre comillas |
| `tramos` | `[[inicio, fin], ...]` en segundos del video fuente, tal como los da `ajustar` |
| `cuidados` | Qué no se puede afirmar al editar, el texto en pantalla obligatorio si lo hay, la voz ajena que se dejó y por qué, la etapa del método de la marca si la evidencia es explícita, y lo que una persona debe confirmar oyendo |
| `subtitulos` | Palabras que la transcripción oyó mal y cómo se escriben. `oído → correcto`, separadas por punto y coma |
| `cierre` | Cierre sugerido para la edición |
| `que_cambia` | Solo en `propuesta`. Qué cambia frente a la versión `criterio` y por qué |
| `empezar` | `true` en las 2 o 3 piezas por las que conviene empezar, en sus dos versiones |
| `texto_esperado` | Lo que se va a oír. **Lo escribe `validar`**, nunca a mano |

Solo `n`, `titulo` y `tramos` son obligatorios para el servidor. Para el
método, una ficha sin `tipo`, `publico`, `duda`, `gancho` y `cuidados` está
incompleta.

**Ganchos en tres capas**, para no confundirlas. El gancho verbal es la
primera frase que se oye y siempre es textual de la persona: lo decide
dónde empieza el primer tramo. El gancho de texto es el letrero y es
editorial: va en `gancho`. El gancho visual es de la edición y no se toca
aquí.

**Títulos y ganchos.** Si el criterio trae «Reglas de títulos y ganchos», mandan. Las
genéricas valen siempre:

- Sin promesas ni absolutos ("siempre", "nunca", "garantizado", "todo el
  día").
- Sin culpar a quien da el testimonio.
- A la marca solo se le acredita lo que la persona dice explícitamente.
- Los términos internos de la marca o del oficio se explican con palabras
  simples cuando el público es la audiencia potencial.
- Sin guiones largos ni dos puntos. En sentence case.

**Orden de entrega (el `n`).** Primero las piezas del tipo de mayor
prioridad, después las de identificación, y luego se alternan. Con guía,
el `n` es el de la guía.

Si la marca cambió el rango de duración, se puede dejar escrito una vez en
el plan con `"rango": [min, max]` junto a `"clips"`.

## Paso 7 · Validar y enviar

```bash
T validar <id> ~/testimonios/<id>/plan.json
T enviar  <id> ~/testimonios/<id>/plan.json
```

`validar` no usa red. Revisa las reglas del servidor (máximo 24 clips y 12
tramos por clip, tramos de 0,3 s o más, en orden, dentro del video, clip de
8 a 90 s) y las del método (duración en el rango, cada borde en silencio y
fuera de toda palabra, cuánto habla cada voz, textos sin guiones largos).
Imprime el texto que saldrá de cada clip y lo guarda como `texto_esperado`.

- Un **error** (✗) frena el envío. Se corrige.
- Un **aviso** no lo frena, pero cada uno es una regla del método. Se
  corrige, o se deja a propósito y se explica en `cuidados` (por ejemplo,
  un clip corto porque la guía lo dictó así).
- **Se lee el `Texto` de cada clip como si fuera la primera vez.** ¿Se
  entiende solo? ¿Empieza y termina en frase completa? ¿Se coló una
  palabra de la otra voz? Es la última oportunidad antes de gastar un
  corte.

`enviar` vuelve a validar y manda el plan. La primera vez no necesita modo.
Si la llamada ya tiene clips exige `--modo reemplazar` o `--modo agregar`.

## Paso 8 · Esperar y verificar

```bash
T estado <id> --esperar
```

Consulta cada 10 s hasta que ningún clip esté cortando (tope 20 minutos) y
compara, clip por clip, el texto esperado con lo que se oyó al volver a
transcribir.

La comparación ignora mayúsculas, tildes y puntuación: el clip se
transcribe de nuevo y esas cosas cambian sin que el corte esté mal.

Debajo de cada clip, la línea `voces` dice cuántas palabras dijo cada voz
**dentro del clip ya cortado**. Las voces se renumeran en cada clip, así
que la `V0` de ahí no es la `V0` de la llamada. Lo que se lee es el
reparto, no el número:

- Una sola voz, o una segunda con 3 palabras o menos (un "sí", un "claro"):
  bien. En un video de una sola persona siempre es así.
- Una segunda voz con más de 3 palabras: el clip sale en REVISAR, salvo que
  `cuidados` ya dijera que esa voz se deja (basta que nombre la voz, la
  pregunta o a quien entrevista). Si es una pregunta que el clip necesita,
  se deja a propósito y se escribe en `cuidados` por qué; si es una
  interrupción o un comentario, se parte el tramo para quitarla.
- Si sale como AVISO y no como REVISAR, es que en esta carpeta no hay
  registro del plan enviado: se lee lo que se oyó y se decide igual.
- `sin verificar todavía`: la nube aún no contó las voces de ese clip.

- **OK:** coincide. Diferencias sueltas en el medio son normales (un número
  escrito distinto, un nombre). Si son nombres o términos de la marca, se
  anotan en `subtitulos`.
- **REVISAR:** se mira el motivo.
  - *Falta una palabra al inicio o al final, o llegó a medias:* el borde
    cayó dentro de la palabra. Se rehace.
  - *Sobra una palabra en un borde:* se coló el final o el arranque de la
    palabra vecina. Se rehace.
  - *La diferencia es la misma palabra escrita de otra forma:* no es un
    corte malo. Se deja y se anota en `subtitulos`.
  - *Aparece una frase que no se planeó:* se rehace y se revisa que no sea
    una zona excluida.
- **ERROR:** el corte falló en la nube. Se reenvía ese clip.

Si al reenviar el servidor responde que esa pieza ya tiene tarjeta o está
en Instant Cut (409), no se reemplaza: la versión nueva va con otro número
y se le dice a la persona cuál es cuál.

## Paso 9 · Rehacer lo que falló

Se mira el borde con `T palabras`, se mueve al silencio vecino con
`T ajustar`, y se arma un plan **solo con los clips que cambian** (mismo `n`
y misma `version`):

```bash
T enviar <id> ~/testimonios/<id>/plan-rehacer.json --modo agregar
T estado <id> --esperar
```

`--modo agregar` reemplaza únicamente esos clips. Nunca se usa
`reemplazar` para corregir una pieza: borraría las demás. Si un clip sigue
en REVISAR tras tres intentos, se deja y se le dice a la persona cuál es y
qué se oye raro, para que lo escuche en la app y decida si lo descarta.

## Paso 10 · Cierre con la persona

Se le dice que los clips ya están en el módulo Testimonios de la app, donde
puede verlos y decidir cuál editar, cuál mandar a Instant Cut y cuál
descartar. Y un resumen corto:

| # | Título | Duración | Tipo |
|---|---|---|---|

Debajo, en una línea cada cosa y solo si aplica: por cuáles empezar, qué
piezas tienen versión `propuesta` y qué cambia, qué clip quedó por revisar,
qué secciones del criterio estaban vacías (o que no hay criterio y dónde
crearlo), y qué pasajes buenos quedaron fuera por una bandera roja.

---

## Atribución

Es lo que más cuida una marca.

1. **Solo lo que la persona dice explícitamente** que recibió de la marca.
   Que el tema sea afín no es prueba.
2. **Nunca se le acredita a la marca** la ayuda de amistades o familia, la
   de grupos o comunidades ajenas a la marca, la de otros proveedores o
   intermediarios, ni un resultado que llegó por contactos propios.
3. **Las estrategias de la persona son suyas.** Lo que hizo por iniciativa
   propia no es algo que le enseñó la marca, aunque se parezca.
4. **[Solo en conversación] Lo que dice quien entrevista sobre la marca no
   es testimonio.** Puede
   servir como mensaje de marca en la edición, nunca como si lo dijera
   quien da el testimonio. Si no está claro quién dice una frase, se anota
   en `cuidados` que hay que confirmarlo oyendo.
5. **Ningún clip da a entender que la marca evita todos los problemas.**

**La prueba rápida:** si la frase de la persona no contiene "la marca me…",
"me dieron…", "me ayudaron…", "me enseñaron…" o un equivalente claro, el
clip no es de evidencia. Puede ser de identificación o de utilidad.

«Qué no debe salir nunca» dice qué no se le puede acreditar a esa marca, y
el brief del producto (`producto.md`) qué promete y cuál es su método: de
ahí sale qué cuenta como evidencia de cada parte.

## Qué no entra nunca

Las banderas rojas de la marca («Qué no debe salir nunca») se suman a estas, que valen para
todas:

| Bandera | Por qué |
|---|---|
| Saludos, conexión, problemas técnicos, despedidas | No aportan |
| **Culpar a quien da el testimonio** de una mala experiencia | Da a entender que lo que salió mal fue culpa suya |
| Dar a entender que todo se arregla con una sola cosa | Es una garantía falsa |
| **Promesas y garantías** de resultado | Un caso no es una promesa |
| **Absolutos** ("todo hecho", "no hay que hacer nada más", "siempre responden") | Sugieren que no hay que trabajar o prometen un servicio que no existe |
| **Cifras y tiempos como promesa** ("en tres meses", "a la semana") | Su caso no es el plazo de todos |
| **Requisitos legales, trámites, edades, precios y pagos** contados como regla | Un relato viejo no es la norma vigente, y cambia por país y por fecha |
| Resultados personales (nivel, empleo, ingresos) como resultado garantizado | Se dejan como su experiencia, nunca como titular |
| Generalizaciones de mercado sin respaldo | Dato que nadie puede sostener |
| **[Solo en conversación]** Lo que diga quien entrevista sobre la marca, presentado como testimonio | No lo dijo quien da el testimonio |
| Datos de terceros que no están en la llamada (nombre completo, empleador, salud) | No dieron su permiso |

Un pasaje con bandera roja no se "arregla" recortándole la frase mala si
lo que queda cambia el sentido de lo que la persona dijo.

**Topes duros.** Un tope es un punto que el corte no cruza: "no pasar de
38:25", "parar antes de que hable de precios". Los ponen la guía, la
«Qué no debe salir nunca» del criterio o una bandera roja de este método. El corte para
antes aunque la frase siga, en la última pausa anterior. Cruzar un tope
"por medio segundo" es cruzarlo.

## Los dos modos

Cada pieza puede tener dos versiones con el **mismo número**, para que la
persona las compare en la pantalla: `criterio` y `propuesta`.

**Con guía del cliente** (`guia.md` existe):

1. La versión `criterio` corta **exactamente** lo que dice la guía: sus
   ventanas, su montaje, sus exclusiones, su numeración.
2. No se suman piezas, preguntas de entrada ni segundos por cuenta propia.
3. Nunca se cruzan sus topes.
4. Lo que la guía permite expresamente (quitar un comentario, eliminar
   repeticiones) se puede aplicar en la versión `criterio` y se anota en
   `cuidados`.
5. Las ideas propias van **solo** como versión `propuesta`, con el mismo
   `n`, y `que_cambia` dice qué cambia frente a la guía y por qué. Solo se
   propone lo que de verdad se cortaría distinto; el resto no lleva
   propuesta.
6. Si una ventana de la guía contiene una bandera roja del criterio o del
   método, la versión `criterio` igual sigue la guía, `cuidados` lo
   advierte con el minuto y el motivo, y la `propuesta` muestra la
   alternativa sin esa frase.

**Sin guía:**

1. La versión `criterio` es la aplicación **conservadora** del criterio de
   la marca y de este método: ventanas limpias, pocos tramos, nada dudoso.
2. La versión `propuesta` es el lugar de las apuestas: un montaje más
   apretado, una pieza dividida en serie, una apertura distinta.

En los dos modos, una pieza nueva que solo existe como apuesta lleva un `n`
que no use ninguna pieza `criterio`, va como `propuesta`, y su `que_cambia`
empieza diciendo que es una pieza nueva.

Una instrucción de la persona en el chat ("solo donde hable de X") cambia
qué se busca en cualquiera de los dos modos. No cambia las banderas rojas
ni los topes de la guía.

## Cuando las voces no se distinguen

**[Solo en conversación]** En un video de una sola persona no hay voces que
separar y esta sección no aplica.

La transcripción separa las voces sola y a veces falla. Se nota cuando
`contexto` muestra una sola voz en una llamada de dos personas, cuando una
voz tiene muy pocas palabras, o cuando en `palabras` la voz cambia a mitad
de una frase.

1. Se decide quién habla **por el contenido**: quien saluda, presenta y
   pregunta es quien entrevista; quien cuenta su historia en primera
   persona da el testimonio. «Cómo son estas llamadas», en el criterio, dice quiénes son.
2. Los bordes se ponen en los cambios de turno que se leen en el texto
   (fin de pregunta, inicio de respuesta), no en la etiqueta de voz.
3. El reparto de voces de `validar` se toma como pista, no como prueba. El
   `Texto` de cada clip se lee buscando preguntas o comentarios que no son
   de quien da el testimonio.
4. Toda frase de la que no se sabe quién la dice se deja fuera. Si es
   imprescindible, `cuidados` pide confirmarla oyendo antes de editar.
5. Al cerrar se le dice a la persona que la llamada llegó sin voces
   separadas y que revise ese punto al ver los clips.

## Si hay varias llamadas

"Qué testimonios hay para cortar" se responde con `T lista`. Si la persona
quiere una recomendación de cuál cortar entre varias, se baja el contexto
de cada una, se hace el mapa (pasos 1 a 3) y se comparan con cuatro
preguntas:

1. **Aporte concreto de la marca.** ¿Hay pasajes donde la persona dice qué
   recibió y qué hizo con eso?
2. **Variedad.** ¿Sirve para más de un público y más de un tema?
3. **Historias que se entienden en menos de un minuto.**
4. **Riesgo.** ¿Cuánto hay que excluir por banderas rojas?

Gana la que reúne problema, ayuda, acción y aprendizaje. Se le dice a la
persona cuál y por qué, y para qué tema puntual servirían las otras. No se
corta ninguna hasta que ella elija.

## Comprobación final, clip por clip

- [ ] Se entiende sin haber visto la llamada.
- [ ] Tiene una sola duda, una escena y una idea cerrada.
- [ ] Dura lo que pide el rango en bruto.
- [ ] Ninguna palabra quedó cortada: `estado` dio OK, o el REVISAR está
      explicado.
- [ ] **[Solo en conversación]** No tiene interrupciones ni comentarios de
      quien entrevista; si se dejó su pregunta es porque el clip gana con
      ella, y está anotada en `cuidados`.
- [ ] Lo que se le acredita a la marca lo dice la persona explícitamente.
- [ ] No tiene banderas rojas ni cruza ningún tope.
- [ ] Si toca tiempos, cifras o resultados, conserva la frase que equilibra
      o `cuidados` pide el texto en pantalla.
- [ ] La ficha está completa y sus textos van sin guiones largos ni dos
      puntos.
- [ ] Con guía: la versión `criterio` es la guía al pie de la letra y toda
      idea propia está en `propuesta` con su `que_cambia`.

## Lo que salió mal una vez

En un corte hecho a mano, el cliente había entregado una guía con sus
ventanas y sus límites. La primera entrega mezcló en el mismo paquete las
piezas de la guía con ideas propias: una serie en varias partes que la
guía había descartado, una frase de quien entrevistaba usada como cierre,
aperturas reordenadas. Y dos piezas pasaron por unos segundos de topes que
la guía decía textualmente que no se cruzaran.

Las ideas no eran malas. El resultado fue que quien revisaba dejó de
confiar en **todos** los clips, también en los que estaban bien, porque ya
no podía saber cuál era su guía y cuál una ocurrencia. Hubo que rehacer la
entrega completa.

De ahí salen tres reglas que no se negocian: la guía se corta al pie de la
letra, sus topes no se cruzan ni por medio segundo, y toda idea propia va
aparte, con el mismo número, diciendo qué cambia y por qué.

Otras tres cosas que se aprendieron en ese mismo corte:

- Los tiempos de la transcripción no alcanzan para cortar. Varias entradas
  hubo que moverlas entre 0,1 y 0,3 s para no arrancar con media palabra.
  Por eso el borde va en el silencio medido.
- Cada clip se vuelve a transcribir antes de darlo por bueno. Siempre.
- La calidad de un clip es la de la fuente. No se promete más resolución
  de la que tiene el video que subió la persona (`contexto` la muestra).
