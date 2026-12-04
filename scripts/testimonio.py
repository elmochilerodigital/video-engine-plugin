#!/usr/bin/env python3
"""testimonio.py: recortes de testimonio contra el módulo Testimonios de la app.

La nube ya transcribió la llamada por palabra y midió sus silencios. Aquí se
baja ese material, se fijan entradas y salidas sobre las palabras con tiempos
y se manda el plan de cortes. Cortar y volver a transcribir cada clip lo hace
la nube: este script nunca usa ffmpeg ni whisper, solo la librería estándar
de python3. El método que decide QUÉ cortar vive en recortes/METODO.md.

  testimonio.py lista
        las llamadas que están listas para cortar o ya tienen clips.
  testimonio.py contexto <id>
        baja a ~/testimonios/<id>/ el criterio de la marca, el ADN, la guía
        de esa llamada (si hay) y la transcripción (frases.txt, palabras.json,
        silencios.json), y resume lo que llegó.
  testimonio.py palabras <id> <inicio> <fin>
        las palabras entre dos tiempos, con su segundo exacto, su voz y los
        silencios medidos que hay entre ellas.
  testimonio.py ajustar <id> <inicio> <fin>
        la entrada y la salida exactas de un tramo: 80 ms antes de la primera
        palabra y 150 ms después de la última, dentro del silencio medido.
  testimonio.py validar <id> <plan.json> [--min 25] [--max 55]
        las reglas del servidor y las del método, sin red. Escribe en el plan
        el texto que saldrá de cada clip (texto_esperado).
  testimonio.py enviar <id> <plan.json> [--modo reemplazar|agregar] [--forzar]
        valida y manda el plan. La nube corta y vuelve a transcribir.
  testimonio.py estado <id> [--esperar]
        el avance. Con --esperar consulta cada 10 s hasta que ningún clip
        esté cortando y compara lo que se esperaba oír con lo que se oyó.

Opciones de todos: --client <marca> (la llave de esa marca en máquinas con
varias), --cuenta <uuid> (con llave personal, la cuenta en la que se trabaja;
viaja como cabecera x-cuenta; solo `lista` la necesita, y solo si esa persona
trabaja en varias cuentas: al nombrar una llamada la cuenta sale de ella) y --dir <carpeta> (en vez de ~/testimonios/<id>).
Los tiempos se escriben en segundos (1815.9), mm:ss (30:15.9) o hh:mm:ss.

La llave se resuelve como en el resto del plugin (scripts/_secret.sh):
~/.ia-nomads/config o ENGINE_CONFIG, ENGINE_SECRET, ENGINE_SECRET_<MARCA> con
--client, y en una sesión en la nube de Anthropic va sin llave porque el proxy
del entorno adjunta Authorization: Bearer. El gateway sale de
ENGINE_GATEWAY_URL (por defecto https://app.ianomads.com). La llave nunca se
imprime ni viaja a otro host que no sea el gateway.

Códigos de salida: 0 bien, 1 error (una línea que dice la causa y qué hacer),
2 cuando `estado` encuentra clips por revisar.
"""
import argparse
import bisect
import difflib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request

AIRE_ANTES = 0.08      # segundos de aire antes de la primera palabra
AIRE_DESPUES = 0.15    # segundos de aire después de la última
TOLERANCIA = 0.30      # cuánto se le cree de más o de menos al tiempo de una palabra
# Sin pausa medida entre dos palabras, el tiempo que da la transcripción llega
# tarde al arranque real y corto al final (medido en una llamada real: de 130
# a 370 ms). El borde se corre esto hacia la palabra vecina para no comerse
# la que se quiere; si se cuela la vecina, la verificación lo dice.
PEGADO = 0.20
DUR_MIN, DUR_MAX = 25.0, 55.0   # duración en bruto por defecto del método

# Reglas que el servidor rechaza (docs/testimonios-contrato.md de la web).
MAX_CLIPS, MAX_TRAMOS = 24, 12
TRAMO_MIN, TOTAL_MIN, TOTAL_MAX = 0.3, 8.0, 90.0
VERSIONES = ("criterio", "propuesta")
CAMPOS_PLAN = ("n", "version", "titulo", "tipo", "publico", "duda", "gancho", "tramos",
               "cuidados", "subtitulos", "cierre", "que_cambia", "empezar", "texto_esperado")
LARGO_MAX = {"tipo": 80, "publico": 120}   # texto libre, con tope en el servidor
CAMPOS_TEXTO = ("titulo", "tipo", "publico", "duda", "gancho", "cuidados", "subtitulos",
                "cierre", "que_cambia")
MODOS = ("reemplazar", "agregar")

# --esperar pregunta cada 10 s: cortar y volver a transcribir un clip toma
# decenas de segundos, y cada consulta es UNA petición por la llamada entera.
ESPERA_CADA, ESPERA_TOPE = 10, 20 * 60

EPS = 1e-6
AGENTE = "video-engine-plugin/testimonio"


class Fallo(Exception):
    """Un error que se le cuenta a la persona en una línea."""


# ── Llave y gateway ──

def nube_sesion_motivo():
    """La misma regla de scripts/_nube_sesion.sh."""
    f = os.environ.get("ENGINE_NUBE_SESION", "")
    if f == "1":
        return "ENGINE_NUBE_SESION=1"
    if f == "0":
        return None
    if os.environ.get("CLAUDE_CODE_REMOTE", "") == "true":
        return "CLAUDE_CODE_REMOTE=true"
    if os.path.exists("/etc/ia-nomads/nube"):
        return "la marca /etc/ia-nomads/nube"
    return None


def sin_llave_ok():
    return os.environ.get("ENGINE_AUTH_PROXY", "") == "1" or nube_sesion_motivo() is not None


def leer_config():
    ruta = os.environ.get("ENGINE_CONFIG") or os.path.join(os.path.expanduser("~"), ".ia-nomads", "config")
    cfg = {}
    try:
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                m = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", linea)
                if m:
                    cfg[m.group(1)] = m.group(2).strip("\"'")
    except OSError:
        pass
    return ruta, cfg


def nombre_llave(marca):
    return "ENGINE_SECRET_" + re.sub(r"[^A-Z0-9]", "_", marca.upper())


def resolver_llave(marca):
    """(llave, por dónde llegó). Llave vacía = la pone el proxy de la nube."""
    ruta, cfg = leer_config()
    proxy = "sin llave en disco, la pone el proxy de la nube"
    if marca:
        k = nombre_llave(marca)
        llave = cfg.get(k) or os.environ.get(k) or ""
        if llave:
            return llave, "llave de %s" % marca
        if sin_llave_ok():
            return "", proxy
        raise Fallo('No hay llave para "%s": falta %s en %s. Guárdala con el Paso 1 del skill o revisa '
                    "cómo se escribe la marca." % (marca, k, ruta))
    llave = os.environ.get("ENGINE_SECRET") or cfg.get("ENGINE_SECRET") or ""
    if llave:
        return llave, "llave de la máquina"
    nombradas = {k: v for k, v in cfg.items() if k.startswith("ENGINE_SECRET_") and v}
    if len(set(nombradas.values())) == 1:
        k = sorted(nombradas)[0]
        return nombradas[k], "llave de %s" % k[len("ENGINE_SECRET_"):].lower()
    if nombradas:
        marcas = ", ".join(sorted(k[len("ENGINE_SECRET_"):].lower() for k in nombradas))
        raise Fallo("Esta máquina tiene llaves de varias marcas (%s) y el sistema nunca adivina: "
                    "repite el comando con --client <marca>." % marcas)
    if sin_llave_ok():
        return "", proxy
    raise Fallo("No hay llave en %s y esta no es una sesión en la nube: pídele a la persona la llave "
                "que le dio IA Nomads y guárdala con el Paso 1 del skill." % ruta)


class Sesion:
    def __init__(self, args):
        self.marca = getattr(args, "client", None) or None
        self.cuenta = getattr(args, "cuenta", None) or None
        self._llave = None
        _, cfg = leer_config()
        self.gateway = (os.environ.get("ENGINE_GATEWAY_URL") or cfg.get("ENGINE_GATEWAY_URL")
                        or "https://app.ianomads.com").rstrip("/")

    def recordar(self, carpeta):
        """Lo que no se dijo en este comando sale de lo que se dijo al bajar el contexto."""
        try:
            with open(os.path.join(carpeta, "sesion.json"), encoding="utf-8") as f:
                previo = json.load(f)
        except (OSError, ValueError):
            previo = {}
        self.marca = self.marca or previo.get("client") or None
        self.cuenta = self.cuenta or previo.get("cuenta") or None

    def guardar(self, carpeta):
        escribir(os.path.join(carpeta, "sesion.json"),
                 json.dumps({"client": self.marca, "cuenta": self.cuenta}, ensure_ascii=False) + "\n")

    def llave(self):
        if self._llave is None:
            if self.cuenta and not re.match(r"^[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$", self.cuenta):
                raise Fallo('--cuenta espera el id de la cuenta (un uuid), no "%s": cópialo de la app.' % self.cuenta)
            self._llave = resolver_llave(self.marca)
        return self._llave[0]

    def api(self, accion, **cuerpo):
        llave = self.llave()
        cab = {"content-type": "application/json", "user-agent": AGENTE}
        if llave:
            cab["x-engine-secret"] = llave
        if self.cuenta:
            cab["x-cuenta"] = self.cuenta
        host = self.gateway.split("://", 1)[-1].split("/", 1)[0]
        req = urllib.request.Request(self.gateway + "/api/testimonios", method="POST", headers=cab,
                                     data=json.dumps(dict(cuerpo, action=accion)).encode())
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                codigo, crudo = r.status, r.read()
        except urllib.error.HTTPError as e:
            codigo, crudo = e.code, e.read()
        except (urllib.error.URLError, OSError) as e:
            motivo = getattr(e, "reason", e)
            raise Fallo("El gateway %s no responde (%s): revisa la conexión y, en la nube, que %s esté en los "
                        "dominios permitidos del entorno." % (host, motivo, host))
        try:
            resp = json.loads(crudo or b"{}")
        except ValueError:
            resp = {}
        if not isinstance(resp, dict):
            resp = {}
        if codigo == 200 and resp.get("ok") is not False:
            return resp
        dicho = str(resp.get("error") or "").strip() or "sin detalle"
        if codigo in (401, 403):
            if not llave:
                extra = (" Esta sesión va sin llave en disco (%s): revisa el secreto de red del entorno, con host %s "
                         "y cabecera Authorization con prefijo Bearer." % (nube_sesion_motivo() or "ENGINE_AUTH_PROXY=1", host))
            else:
                extra = (" Revisa que la llave siga vigente y sea de esta marca, que la persona tenga el permiso del "
                         "motor y que la cuenta tenga el módulo Testimonios.%s" %
                         (" Con una llave personal que trabaja en varias cuentas, `lista` necesita --cuenta <uuid>." if accion == "skill-lista" else ""))
            raise Fallo("El gateway respondió %s (%s).%s" % (codigo, dicho, extra))
        if codigo == 404 and not resp:
            raise Fallo("El gateway %s no conoce /api/testimonios (404): el módulo Testimonios todavía no está "
                        "disponible ahí. Avisa a IA Nomads." % host)
        if codigo == 404:
            raise Fallo("%s (404). Revisa el id con `testimonio.py lista`." % dicho)
        if codigo == 409 and accion == "skill-contexto":
            raise Fallo("La llamada todavía no está transcrita (%s): espera a que quede lista en el módulo Testimonios "
                        "y repite `contexto`." % dicho)
        if codigo == 409 and accion == "skill-plan":
            raise Fallo("%s (409). Una pieza con ese número y versión ya tiene tarjeta o está en Instant Cut y no se "
                        "reemplaza: dale otro número a esa pieza en el plan y vuelve a enviar." % dicho)
        if 400 <= codigo < 500:
            raise Fallo("El servidor no aceptó «%s» (%s): %s. Corrige eso y vuelve a correr el comando." % (accion, codigo, dicho))
        raise Fallo("El gateway respondió %s en «%s» (%s): espera un minuto y repite. Si sigue, avisa a IA Nomads." %
                    (codigo, accion, dicho if resp else crudo[:160].decode("utf-8", "replace").replace("\n", " ")))


def bajar(url, nombre):
    """Una URL firmada de la bodega. Va SIN la llave: no es el gateway."""
    if not isinstance(url, str) or not url.lower().startswith(("https://", "http://")):
        raise Fallo("El servidor no entregó la dirección de %s: la llamada puede no estar transcrita todavía. "
                    "Revísala en el módulo Testimonios de la app." % nombre)
    host = url.split("://", 1)[-1].split("/", 1)[0]
    try:
        req = urllib.request.Request(url, headers={"user-agent": AGENTE})
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        raise Fallo("No se pudo bajar %s (HTTP %s): la dirección firmada dura una hora. Vuelve a correr `contexto`." % (nombre, e.code))
    except (urllib.error.URLError, OSError) as e:
        raise Fallo("No se pudo bajar %s (%s): en la nube, revisa que %s esté en los dominios permitidos del entorno." %
                    (nombre, getattr(e, "reason", e), host))


# ── Utilidades ──

def escribir(ruta, contenido):
    os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
    tmp = ruta + ".tmp"
    modo = "wb" if isinstance(contenido, bytes) else "w"
    with open(tmp, modo, **({} if modo == "wb" else {"encoding": "utf-8"})) as f:
        f.write(contenido)
    os.replace(tmp, ruta)


def carpeta_de(args):
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9_.-]*$", args.id or ""):
        raise Fallo('"%s" no parece el id de una llamada: cópialo del módulo Testimonios o de `testimonio.py lista`.' % args.id)
    if getattr(args, "dir", None):
        return os.path.abspath(os.path.expanduser(args.dir))
    return os.path.join(os.path.expanduser("~"), "testimonios", args.id)


def a_segundos(txt):
    t = str(txt).strip().replace(",", ".")
    partes = t.split(":")
    try:
        if not 1 <= len(partes) <= 3:
            raise ValueError
        seg = 0.0
        for p in partes:
            seg = seg * 60 + float(p)
        if seg < 0:
            raise ValueError
        return seg
    except ValueError:
        raise Fallo('No entiendo el tiempo "%s": usa segundos (1815.9), mm:ss (30:15.9) o hh:mm:ss (00:30:15.9).' % txt)


def reloj(t, decimales=3):
    unidad = 10 ** decimales
    total = int(round(max(t, 0) * unidad))
    h, total = divmod(total, 3600 * unidad)
    m, total = divmod(total, 60 * unidad)
    ancho = 3 + decimales if decimales else 2
    return "%02d:%02d:%0*.*f" % (h, m, ancho, decimales, total / float(unidad))


def duracion_txt(t):
    t = int(round(t or 0))
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return "%d:%02d:%02d" % (h, m, s) if h else "%d:%02d" % (m, s)


def miles(n):
    return ("%d" % n) if n < 10000 else ("{:,}".format(n).replace(",", "."))


def seg(x):
    """Un tiempo en segundos como va en el plan: máximo 3 decimales."""
    return float(("%.3f" % x).rstrip("0").rstrip("."))


def voz_txt(v):
    if v is None or v == "":
        return "V?"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return "V%d" % int(v)
    s = str(v).strip()
    return "V" + s if s.isdigit() else s


# ── La transcripción en disco ──

class Palabra:
    __slots__ = ("ini", "fin", "txt", "voz", "s_ini", "s_fin")

    def __init__(self, ini, fin, txt, voz):
        self.ini, self.fin, self.txt, self.voz = ini, fin, txt, voz
        self.s_ini, self.s_fin = ini, fin   # dónde suena de verdad (sin los silencios medidos)

    @property
    def medio(self):
        return (self.s_ini + self.s_fin) / 2.0


def leer_json(ruta, que):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except OSError:
        return None
    except ValueError as e:
        raise Fallo("%s no es un JSON válido (%s): %s. Vuelve a bajarlo con `contexto`." % (que, ruta, e))


def suena(ini, fin, sil, sil_ini):
    """El tramo de [ini, fin] que no es silencio medido. La transcripción suele
    pegarle a una palabra la pausa de antes o la de después; el silencio medido
    sobre el audio dice dónde suena de verdad."""
    k = max(bisect.bisect_right(sil_ini, ini) - 1, 0)
    piezas, cur = [], ini
    while k < len(sil) and sil[k][0] < fin:
        s0, s1 = sil[k]
        if s1 > cur:
            if s0 > cur:
                piezas.append((cur, min(s0, fin)))
            cur = max(cur, s1)
        k += 1
    if cur < fin:
        piezas.append((cur, fin))
    if not piezas:
        return ini, fin
    firmes = [p for p in piezas if p[1] - p[0] >= 0.06] or [max(piezas, key=lambda p: p[1] - p[0])]
    return firmes[0][0], firmes[-1][1]


def cargar(carpeta):
    """(palabras, silencios, hay_silencios). Corta con un mensaje si falta la transcripción."""
    crudo = leer_json(os.path.join(carpeta, "palabras.json"), "palabras.json")
    if crudo is None:
        raise Fallo("No está la transcripción en %s: corre primero `testimonio.py contexto <id>`." % carpeta)
    sil_crudo = leer_json(os.path.join(carpeta, "silencios.json"), "silencios.json")
    sil = []
    for s in sil_crudo or []:
        try:
            a, b = float(s[0]), float(s[1])
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        if b > a:
            sil.append((a, b))
    sil.sort()
    sil_ini = [s[0] for s in sil]
    palabras = []
    for p in crudo if isinstance(crudo, list) else []:
        try:
            ini, fin, txt = float(p[0]), float(p[1]), str(p[2]).strip()
        except (TypeError, ValueError, IndexError, KeyError):
            continue
        if not txt:
            continue
        w = Palabra(ini, max(fin, ini), txt, voz_txt(p[3] if len(p) > 3 else None))
        if sil and w.fin > w.ini:
            w.s_ini, w.s_fin = suena(w.ini, w.fin, sil, sil_ini)
        palabras.append(w)
    if not palabras:
        raise Fallo("palabras.json llegó sin palabras: la transcripción de esta llamada no sirve para cortar. "
                    "Reinténtala desde el módulo Testimonios o avisa a IA Nomads.")
    palabras.sort(key=lambda w: (w.ini, w.fin))
    return palabras, sil, sil_crudo is not None and bool(sil)


def silencio_en(sil, t):
    """El silencio medido que contiene el instante t, o None."""
    k = bisect.bisect_right([s[0] for s in sil], t + EPS) - 1
    if k >= 0 and sil[k][0] - EPS <= t <= sil[k][1] + EPS:
        return sil[k]
    return None


def dentro(palabras, a, b):
    """Índices de las palabras que suenan dentro de [a, b]."""
    return [k for k, w in enumerate(palabras) if a - EPS <= w.medio <= b + EPS]


def voces_de(palabras, idx):
    """[(voz, segundos, palabras, [textos])] de mayor a menor."""
    acc = {}
    for k in idx:
        w = palabras[k]
        v = acc.setdefault(w.voz, [0.0, 0, []])
        v[0] += max(w.s_fin - w.s_ini, 0.0)
        v[1] += 1
        v[2].append(w.txt)
    return sorted(((v, d[0], d[1], d[2]) for v, d in acc.items()), key=lambda x: -x[1])


def voces_txt(reparto, con_palabras=True):
    total = sum(r[1] for r in reparto) or 1.0
    trozos = []
    for n, (v, segs, cuantas, textos) in enumerate(reparto):
        t = "%s %d%% (%s palabra%s" % (v, round(100 * segs / total), miles(cuantas), "" if cuantas == 1 else "s")
        if con_palabras and n > 0 and cuantas <= 14:
            t += ": «%s»" % " ".join(textos)
        trozos.append(t + ")")
    return " · ".join(trozos)


# ── ajustar ──

def ajustar_tramo(palabras, sil, a, b):
    """La entrada y la salida exactas de un tramo, con sus notas."""
    idx = dentro(palabras, a, b)
    if not idx:
        raise Fallo("No hay palabras entre %s y %s: mira qué se dice ahí con `testimonio.py palabras`." % (reloj(a), reloj(b)))
    i, j = idx[0], idx[-1]
    # Un borde aproximado que cae DENTRO de una palabra la pide entera: basta
    # señalar la primera y la última palabra, no acertarles el centro.
    if i > 0 and palabras[i - 1].s_ini < a < palabras[i - 1].s_fin - 0.02:
        i -= 1
    if j + 1 < len(palabras) and palabras[j + 1].s_ini + 0.02 < b < palabras[j + 1].s_fin:
        j += 1
    pri, ult = palabras[i], palabras[j]
    antes = palabras[i - 1] if i > 0 else None
    luego = palabras[j + 1] if j + 1 < len(palabras) else None
    avisos = []

    # Entrada: el silencio que termina donde arranca la primera palabra.
    piso = antes.s_fin - 0.05 if antes else -1.0
    cand = [s for s in sil if pri.s_ini - TOLERANCIA <= s[1] <= pri.s_ini + EPS and s[1] >= piso]
    if cand:
        s0, s1 = max(cand, key=lambda s: s[1])
        entrada = max(s1 - AIRE_ANTES, s0, 0.0)
        nota_e = "%d ms antes de «%s» · silencio de %.2f s (%s a %s)" % (round((s1 - entrada) * 1000), pri.txt, s1 - s0, seg(s0), seg(s1))
    else:
        tope = antes.s_fin if antes else 0.0
        hueco = pri.s_ini - tope
        if antes and hueco < AIRE_ANTES:
            # Pegada a la palabra anterior: se entra un poco antes, sin pasar
            # de la mitad de esa palabra (así no entra al texto del clip).
            entrada = max(pri.s_ini - PEGADO, antes.medio + 0.03, 0.0)
            entrada = min(entrada, pri.s_ini)
        else:
            entrada = max(pri.s_ini - AIRE_ANTES, tope, 0.0)
        nota_e = "%d ms antes de «%s» · sin silencio medido" % (round((pri.s_ini - entrada) * 1000), pri.txt)
        if antes and hueco < AIRE_ANTES:
            avisos.append("no hay pausa entre «%s» y «%s»: la entrada se adelanta %d ms para no comerse el arranque. "
                          "Puede colarse el final de «%s»; mira ese borde en la verificación."
                          % (antes.txt, pri.txt, round((pri.s_ini - entrada) * 1000), antes.txt))
        elif antes:
            avisos.append("antes de «%s» hay una pausa corta (%d ms) que no llega a silencio medido: se puede usar, "
                          "confírmalo en la verificación." % (pri.txt, round(hueco * 1000)))

    # Salida: el silencio que empieza donde termina la última palabra.
    techo = luego.s_ini + 0.05 if luego else float("inf")
    cand = [s for s in sil if ult.s_fin - EPS <= s[0] <= ult.s_fin + TOLERANCIA and s[0] <= techo]
    if cand:
        s0, s1 = min(cand, key=lambda s: s[0])
        salida = min(s0 + AIRE_DESPUES, s1)
        nota_s = "%d ms después de «%s» · silencio de %.2f s (%s a %s)" % (round((salida - s0) * 1000), ult.txt, s1 - s0, seg(s0), seg(s1))
    else:
        tope = luego.s_ini if luego else ult.s_fin + AIRE_DESPUES
        hueco = tope - ult.s_fin
        if luego and hueco < AIRE_DESPUES:
            salida = min(ult.s_fin + PEGADO, luego.medio - 0.03)
            salida = max(salida, ult.s_fin)
        else:
            salida = max(min(ult.s_fin + AIRE_DESPUES, tope), ult.s_fin)
        nota_s = "%d ms después de «%s» · sin silencio medido" % (round((salida - ult.s_fin) * 1000), ult.txt)
        if luego and hueco < AIRE_DESPUES:
            avisos.append("no hay pausa entre «%s» y «%s»: la salida se alarga %d ms para no cortar el final. "
                          "Puede colarse el arranque de «%s»; mira ese borde en la verificación."
                          % (ult.txt, luego.txt, round((salida - ult.s_fin) * 1000), luego.txt))

    pausas = []
    for s0, s1 in sil:
        if s0 >= entrada and s1 <= salida and s1 - s0 >= 1.0 and s0 >= pri.s_fin and s1 <= ult.s_ini + EPS:
            pausas.append((s0, s1))
    return {"entrada": entrada, "salida": salida, "i": i, "j": j, "nota_e": nota_e, "nota_s": nota_s,
            "avisos": avisos, "pausas": pausas}


def cmd_ajustar(args):
    carpeta = carpeta_de(args)
    palabras, sil, hay_sil = cargar(carpeta)
    a, b = a_segundos(args.inicio), a_segundos(args.fin)
    if b <= a:
        raise Fallo("El fin (%s) tiene que ir después del inicio (%s)." % (args.fin, args.inicio))
    r = ajustar_tramo(palabras, sil, a, b)
    e, s, i, j = r["entrada"], r["salida"], r["i"], r["j"]
    txts = [w.txt for w in palabras[i:j + 1]]
    print("Tramo pedido    %s → %s" % (reloj(a), reloj(b)))
    print("Tramo ajustado  %s → %s  (%.2f s)" % (reloj(e), reloj(s), s - e))
    print("  entrada  %-9s %s" % (seg(e), r["nota_e"]))
    print("  salida   %-9s %s" % (seg(s), r["nota_s"]))
    print("  empieza  «%s»" % " ".join(txts[:8]))
    print("  termina  «%s»" % " ".join(txts[-8:]))
    print("  voces    %s" % voces_txt(voces_de(palabras, range(i, j + 1))))
    for s0, s1 in r["pausas"]:
        print("  pausa    %.1f s en %s: si es una espera, parte el tramo ahí" % (s1 - s0, reloj(s0, 1)))
    if not hay_sil:
        print("  AVISO    esta llamada no trae silencios medidos: los bordes salen solo de la transcripción")
    for av in r["avisos"]:
        print("  AVISO    " + av)
    print("Para el plan    [%s, %s]" % (seg(e), seg(s)))
    return 0


# ── palabras ──

def cmd_palabras(args):
    carpeta = carpeta_de(args)
    palabras, sil, hay_sil = cargar(carpeta)
    a, b = a_segundos(args.inicio), a_segundos(args.fin)
    if b <= a:
        raise Fallo("El fin (%s) tiene que ir después del inicio (%s)." % (args.fin, args.inicio))
    sel = [w for w in palabras if w.fin > a and w.ini < b]
    if not sel:
        raise Fallo("No hay palabras entre %s y %s (la llamada termina en %s)." % (reloj(a), reloj(b), reloj(palabras[-1].fin)))
    eventos = [(w.s_ini, 0, w) for w in sel]
    eventos += [(s0, 1, (s0, s1)) for s0, s1 in sil if s1 > a and s0 < b]
    eventos.sort(key=lambda x: (x[0], x[1]))
    print("%s → %s · %d palabras%s" % (reloj(a), reloj(b), len(sel), "" if hay_sil else " · sin silencios medidos"))
    for _, tipo, x in eventos:
        if tipo:
            print("    ··· silencio %.2f s (%s a %s)" % (x[1] - x[0], seg(x[0]), seg(x[1])))
        else:
            print("%s (%8.2f)  %-3s %s" % (reloj(x.s_ini), x.s_ini, x.voz, x.txt))
    return 0


# ── validar ──

def leer_plan(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            plan = json.load(f)
    except OSError:
        raise Fallo("No encuentro el plan en %s: revisa la ruta." % ruta)
    except ValueError as e:
        raise Fallo("El plan %s no es un JSON válido (%s): corrige la sintaxis." % (ruta, e))
    if isinstance(plan, list):
        plan = {"clips": plan}
    if not isinstance(plan, dict) or not isinstance(plan.get("clips"), list) or not plan["clips"]:
        raise Fallo('El plan %s no trae clips: debe ser {"clips": [ ... ]} como recortes/plan-ejemplo.json.' % ruta)
    return plan


def guardar_plan(ruta, plan):
    txt = json.dumps(plan, ensure_ascii=False, indent=2)
    # Los tramos de cada clip en una sola línea: [[inicio, fin], [inicio, fin]].
    txt = re.sub(r'"tramos": \[[\s\d.,\[\]-]*\]', lambda m: re.sub(r"\s+", " ", m.group(0)).replace("[ ", "[").replace(" ]", "]"), txt)
    escribir(ruta, txt + "\n")


def rango_de(args, plan):
    r = plan.get("rango") if isinstance(plan.get("rango"), list) and len(plan.get("rango")) == 2 else None
    try:
        lo = float(args.min if args.min is not None else (r[0] if r else DUR_MIN))
        hi = float(args.max if args.max is not None else (r[1] if r else DUR_MAX))
    except (TypeError, ValueError):
        raise Fallo('El rango de duración del plan no se entiende: escribe "rango": [25, 55] o usa --min y --max.')
    if not 0 < lo < hi:
        raise Fallo("El rango de duración %s a %s no tiene sentido: el mínimo va antes del máximo." % (lo, hi))
    return lo, hi


def validar(plan, palabras, sil, hay_sil, duracion, lo, hi, imprimir=True):
    """Devuelve (errores, avisos, cambió_el_plan). Los errores frenan el envío."""
    errores, avisos, cambio = 0, 0, False
    clips = plan["clips"]

    def linea(txt=""):
        if imprimir:
            print(txt)

    if len(clips) > MAX_CLIPS:
        errores += 1
        linea("✗ El plan trae %d clips y el servidor acepta máximo %d por envío." % (len(clips), MAX_CLIPS))
    vistos = {}
    for pos, c in enumerate(clips, 1):
        err, av = [], []
        if not isinstance(c, dict):
            errores += 1
            linea("✗ El clip en la posición %d no es un objeto." % pos)
            continue
        n, version = c.get("n"), c.get("version") or "criterio"
        titulo = c.get("titulo")
        linea("── Clip %s · %s · «%s» ──" % (n if n is not None else "?", version, titulo or "sin título"))
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            err.append("`n` tiene que ser un número entero desde 1")
        if version not in VERSIONES:
            err.append("`version` solo puede ser criterio o propuesta")
        if not isinstance(titulo, str) or not titulo.strip():
            err.append("falta `titulo`")
        clave = (n, version)
        if clave in vistos:
            err.append("el clip %s en versión %s está dos veces en el plan (posiciones %d y %d)" % (n, version, vistos[clave], pos))
        vistos[clave] = pos
        sobran = [k for k in c if k not in CAMPOS_PLAN and not k.startswith("_")]
        if sobran:
            av.append("campos que el servidor no conoce y no se envían: %s" % ", ".join(sobran))
        if version == "propuesta" and not str(c.get("que_cambia") or "").strip():
            av.append("una propuesta lleva `que_cambia`: qué cambia frente a la versión criterio y por qué")
        for campo in CAMPOS_TEXTO:
            v = c.get(campo)
            if v is None:
                continue
            if not isinstance(v, str):
                err.append("`%s` tiene que ser texto" % campo)
            elif len(v) > LARGO_MAX.get(campo, 10 ** 6):
                err.append("`%s` tiene %d caracteres y el servidor acepta hasta %d" % (campo, len(v), LARGO_MAX[campo]))
            elif "—" in v or "–" in v:
                av.append("`%s` lleva guion largo: los textos que ve el cliente van sin guiones largos" % campo)
            elif campo in ("titulo", "gancho") and ":" in v:
                av.append("`%s` lleva dos puntos: los títulos y ganchos van sin dos puntos" % campo)
        if "empezar" in c and not isinstance(c["empezar"], bool):
            err.append("`empezar` es true o false")

        tramos = c.get("tramos")
        bien = isinstance(tramos, list) and bool(tramos)
        if bien:
            for t in tramos:
                if (not isinstance(t, (list, tuple)) or len(t) != 2
                        or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in t)):
                    bien = False
        if not bien:
            err.append("`tramos` tiene que ser [[inicio, fin], ...] en segundos del video fuente (los da `ajustar`)")
            tramos = []
        if len(tramos) > MAX_TRAMOS:
            err.append("%d tramos: el servidor acepta máximo %d por clip" % (len(tramos), MAX_TRAMOS))

        total, idx_clip, textos = 0.0, [], []
        fin_previo = None
        for k, (a, b) in enumerate(tramos, 1):
            a, b = float(a), float(b)
            det = []
            if b - a < TRAMO_MIN:
                err.append("tramo %d: dura %.2f s y el mínimo es %.1f s" % (k, b - a, TRAMO_MIN))
            if a < 0 or (duracion and b > duracion + 0.01):
                err.append("tramo %d: queda fuera del video (dura %s)" % (k, reloj(duracion or 0)))
            if fin_previo is not None and a < fin_previo - EPS:
                if a < tramos[k - 2][0]:
                    err.append("tramo %d: está antes que el tramo %d. El montaje va en el orden original" % (k, k - 1))
                else:
                    err.append("tramo %d: se pisa %.2f s con el tramo %d. Empieza donde termina el anterior" % (k, fin_previo - a, k - 1))
            fin_previo = b
            total += max(b - a, 0.0)
            idx = dentro(palabras, a, b) if b > a else []
            if b > a and not idx:
                err.append("tramo %d: no contiene ninguna palabra" % k)
            for cual, t in (("entrada", a), ("salida", b)):
                s = silencio_en(sil, t)
                if s:
                    det.append("%s en silencio" % cual)
                    continue
                cortada = next((w for w in palabras if w.s_ini + 0.02 < t < w.s_fin - 0.02), None)
                # El borde que `ajustar` corre hacia la palabra vecina cuando
                # no hay pausa no es un corte a media palabra: es un aviso.
                if cortada is not None and idx:
                    vecina = (cual == "entrada" and 0 <= palabras[idx[0]].s_ini - t <= PEGADO + 0.01 and cortada.medio < t) or \
                             (cual == "salida" and 0 <= t - palabras[idx[-1]].s_fin <= PEGADO + 0.01 and cortada.medio > t)
                    if vecina:
                        av.append("tramo %d: la %s (%s) va pegada a «%s», sin pausa. Mira ese borde en la verificación"
                                  % (k, cual, seg(t), cortada.txt))
                        det.append("%s pegada" % cual)
                        continue
                if cortada is not None:
                    err.append("tramo %d: la %s (%s) cae dentro de la palabra «%s» (%s a %s). Usa `ajustar`"
                               % (k, cual, seg(t), cortada.txt, seg(cortada.s_ini), seg(cortada.s_fin)))
                    det.append("%s DENTRO DE «%s»" % (cual, cortada.txt))
                elif hay_sil:
                    av.append("tramo %d: la %s (%s) no cae en un silencio medido. Revísala con `ajustar`" % (k, cual, seg(t)))
                    det.append("%s sin silencio" % cual)
            if idx:
                pri, ult = palabras[idx[0]], palabras[idx[-1]]
                aire_a, aire_d = pri.s_ini - a, b - ult.s_fin
                if aire_a > 0.6:
                    av.append("tramo %d: %.1f s de espera antes de «%s»" % (k, aire_a, pri.txt))
                if aire_d > 0.8:
                    av.append("tramo %d: %.1f s de espera después de «%s»" % (k, aire_d, ult.txt))
                for s0, s1 in sil:
                    if s0 >= pri.s_fin and s1 <= ult.s_ini + EPS and s1 - s0 >= 1.5:
                        av.append("tramo %d: pausa de %.1f s en %s. Si es una espera, parte el tramo ahí" % (k, s1 - s0, reloj(s0, 1)))
                idx_clip += idx
                textos.append(" ".join(palabras[x].txt for x in idx))
            linea("  Tramo %-2d  %s → %s  (%.2f s)%s" % (k, reloj(a), reloj(b), b - a, " · " + " · ".join(det) if det else ""))

        if tramos:
            if total < TOTAL_MIN or total > TOTAL_MAX:
                err.append("dura %.1f s: el servidor solo acepta clips de %d a %d s" % (total, TOTAL_MIN, TOTAL_MAX))
            elif total < lo or total > hi:
                av.append("dura %.1f s, fuera del rango de %g a %g s en bruto" % (total, lo, hi))
            linea("  Duración  %.1f s en %d tramo%s" % (total, len(tramos), "" if len(tramos) == 1 else "s"))
        if idx_clip:
            reparto = voces_de(palabras, idx_clip)
            linea("  Voces     %s" % voces_txt(reparto))
            if len(reparto) > 1:
                av.append("hablan %d voces: la de quien entrevista solo se deja si el clip no se entiende sin ella, y se anota en `cuidados`" % len(reparto))
            texto = " ".join(textos)
            linea("  Texto     %s" % texto)
            if c.get("texto_esperado") != texto:
                if c.get("texto_esperado"):
                    linea("  Nota      `texto_esperado` no coincidía con los tramos y se volvió a escribir")
                c["texto_esperado"] = texto
                cambio = True
        for e in err:
            linea("  ✗ " + e)
        for a_ in av:
            linea("  AVISO " + a_)
        errores += len(err)
        avisos += len(av)
        linea()
    return errores, avisos, cambio


def preparar_validacion(args):
    carpeta = carpeta_de(args)
    palabras, sil, hay_sil = cargar(carpeta)
    plan = leer_plan(args.plan)
    lo, hi = rango_de(args, plan)
    ctx = leer_json(os.path.join(carpeta, "contexto.json"), "contexto.json") or {}
    try:
        duracion = float((ctx.get("testimonio") or {}).get("duracion") or 0)
    except (TypeError, ValueError):
        duracion = 0.0
    if not duracion:
        duracion = max(palabras[-1].fin, sil[-1][1] if sil else 0.0)
    return carpeta, plan, palabras, sil, hay_sil, duracion, lo, hi


def resumen_validacion(plan, errores, avisos, hay_sil):
    clips = [c for c in plan["clips"] if isinstance(c, dict)]
    crit = sum(1 for c in clips if (c.get("version") or "criterio") == "criterio")
    empezar = sorted({c.get("n") for c in clips if c.get("empezar") is True and isinstance(c.get("n"), int)})
    if not hay_sil:
        print("AVISO esta llamada no trae silencios medidos: los bordes se revisaron solo contra la transcripción")
    print("%d clips (%d criterio, %d propuesta) · empezar aquí: %s" %
          (len(clips), crit, len(clips) - crit, ", ".join(str(n) for n in empezar) or "ninguno marcado"))
    if errores:
        print("✗ %d error%s que frena%s el envío y %d aviso%s. Corrige el plan y vuelve a validar." %
              (errores, "" if errores == 1 else "es", "" if errores == 1 else "n", avisos, "" if avisos == 1 else "s"))
    else:
        print("✓ Plan válido · %d aviso%s%s" % (avisos, "" if avisos == 1 else "s",
              "" if not avisos else " (léelos: no frenan el envío, pero cada uno es una regla del método)"))


def cmd_validar(args):
    carpeta, plan, palabras, sil, hay_sil, duracion, lo, hi = preparar_validacion(args)
    errores, avisos, cambio = validar(plan, palabras, sil, hay_sil, duracion, lo, hi)
    if cambio:
        guardar_plan(args.plan, plan)
    resumen_validacion(plan, errores, avisos, hay_sil)
    return 1 if errores else 0


# ── enviar ──

def cmd_enviar(args):
    carpeta, plan, palabras, sil, hay_sil, duracion, lo, hi = preparar_validacion(args)
    marca_envio = os.path.join(carpeta, "enviado.json")
    modo = args.modo or plan.get("modo")
    if modo not in MODOS:
        if modo:
            raise Fallo('El modo "%s" no existe: usa --modo reemplazar o --modo agregar.' % modo)
        ctx = leer_json(os.path.join(carpeta, "contexto.json"), "contexto.json") or {}
        if os.path.exists(marca_envio) or ctx.get("clips"):
            raise Fallo("Esta llamada ya tiene clips: di qué hacer con ellos. --modo agregar rehace solo los clips de "
                        "este plan (mismo número y versión); --modo reemplazar borra los que no tienen tarjeta y pone estos.")
        modo = "reemplazar"
    errores, avisos, cambio = validar(plan, palabras, sil, hay_sil, duracion, lo, hi)
    if cambio:
        guardar_plan(args.plan, plan)
    resumen_validacion(plan, errores, avisos, hay_sil)
    if errores and not args.forzar:
        return 1
    if errores:
        print("AVISO se envía con errores porque se pidió --forzar: el servidor puede rechazarlo")
    ses = Sesion(args)
    ses.recordar(carpeta)
    clips = [{k: c[k] for k in CAMPOS_PLAN if k in c and c[k] is not None} for c in plan["clips"] if isinstance(c, dict)]
    resp = ses.api("skill-plan", id=args.id, modo=modo, clips=clips)
    hechos = resp.get("clips") or []
    previo = leer_json(marca_envio, "enviado.json") or {}
    cuidados = dict(previo.get("cuidados") or {}) if modo == "agregar" and isinstance(previo, dict) else {}
    for c in clips:
        cuidados["%s|%s" % (c.get("n"), c.get("version") or "criterio")] = c.get("cuidados") or ""
    escribir(marca_envio, json.dumps({"cuando": time.strftime("%Y-%m-%dT%H:%M:%S"), "modo": modo, "clips": hechos,
                                      "cuidados": cuidados}, ensure_ascii=False, indent=2) + "\n")
    print("✓ Plan enviado en modo %s: %d clip%s en la nube, estado %s" %
          (modo, len(hechos) or len(clips), "" if (len(hechos) or len(clips)) == 1 else "s", resp.get("estado") or "cortando"))
    print("  Sigue: testimonio.py estado %s --esperar" % args.id)
    return 0


# ── estado ──

def normalizar(txt):
    t = unicodedata.normalize("NFD", str(txt or "").lower())
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    return re.sub(r"[^\w\s]|_", " ", t).split()


def parecidas(a, b):
    """Dos formas de escribir lo mismo que oyó la transcripción («prefactura», «prefectura»)."""
    return len(a) == len(b) and all(difflib.SequenceMatcher(None, x, y).ratio() >= 0.8 for x, y in zip(a, b))


def comparar(esperado, oido):
    """(veredicto, [motivos]). Un corte a media palabra se ve en los bordes."""
    E, T = normalizar(esperado), normalizar(oido)
    if not E:
        return "REVISAR", ["el plan no llevaba texto esperado: valida el plan antes de enviarlo para poder comparar"]
    if not T:
        return "REVISAR", ["la nube no devolvió transcripción de este clip"]
    sm = difflib.SequenceMatcher(None, E, T, autojunk=False)
    ops = sm.get_opcodes()
    motivos = []

    def borde(op, donde):
        tag, i1, i2, j1, j2 = op
        if tag == "equal":
            return
        falta, sobra = E[i1:i2], T[j1:j2]
        if falta and sobra:
            if parecidas(falta, sobra):
                return
            motivos.append("al %s se esperaba «%s» y se oyó «%s»" % (donde, " ".join(falta), " ".join(sobra)))
        elif falta:
            motivos.append("falta al %s «%s»" % (donde, " ".join(falta)))
        else:
            motivos.append("sobra al %s «%s» (se coló el borde de otra palabra)" % (donde, " ".join(sobra)))

    borde(ops[0], "inicio")
    if len(ops) > 1:
        borde(ops[-1], "final")
    medio = sum(max(i2 - i1, j2 - j1) for tag, i1, i2, j1, j2 in ops[1:-1] if tag != "equal")
    pct = round(100 * sm.ratio())
    if pct < 85:
        motivos.append("solo coincide %d%% del texto" % pct)
    if motivos:
        return "REVISAR", motivos
    nota = "coincide %d%%" % pct
    if medio:
        nota += ", %d palabra%s distinta%s en el medio (normal al volver a transcribir)" % (medio, "" if medio == 1 else "s", "" if medio == 1 else "s")
    return "OK", [nota]


VOZ_AJENA_MAX = 3   # palabras de una segunda voz que se toleran sin anunciarla


def revisar_voces(voces, cuidados):
    """(línea del reparto, nivel, motivo). nivel: None, "AVISO" o "REVISAR".
    `voces` son las palabras por voz DENTRO del clip ya cortado; se renumeran
    en cada clip, así que V0 aquí no es la V0 de la llamada."""
    if not isinstance(voces, dict) or not voces:
        return "sin verificar todavía", None, None
    orden = sorted(((int(n) if isinstance(n, (int, float)) and not isinstance(n, bool) else 0, str(v)) for v, n in voces.items()), reverse=True)
    linea = " · ".join("%s %d palabra%s" % (v, n, "" if n == 1 else "s") for n, v in orden)
    ajenas = sum(n for n, _ in orden[1:])
    if ajenas <= VOZ_AJENA_MAX:
        return linea, None, None
    motivo = "se oyen %d palabras de otra voz además de la principal" % ajenas
    if cuidados is None:
        return linea, "AVISO", motivo + ": no hay registro local del plan para saber si estaba previsto. Lee lo que se oyó"
    if re.search(r"\bvoz\b|\bvoces\b|entrevist|pregunta", " ".join(normalizar(cuidados))):
        return linea, None, None
    return linea, "REVISAR", motivo + " y `cuidados` no lo anunciaba: quita esa voz partiendo el tramo, o déjala y dilo en `cuidados`"


def orden_clip(c):
    return (c.get("n") if isinstance(c.get("n"), int) else 9999, 0 if c.get("version") != "propuesta" else 1)


def cmd_estado(args):
    carpeta = carpeta_de(args)
    ses = Sesion(args)
    ses.recordar(carpeta)
    desde, ultimo, fin_corte = time.time(), None, None
    while True:
        resp = ses.api("skill-estado", id=args.id)
        clips = sorted([c for c in resp.get("clips") or [] if isinstance(c, dict)], key=orden_clip)
        cortando = sum(1 for c in clips if c.get("estado") == "cortando")
        # Cortado no es verificado: la nube vuelve a transcribir cada clip
        # justo después de cortarlo. Se espera también eso, hasta dos minutos
        # contados desde que terminó el último corte.
        sin_oir = sum(1 for c in clips if c.get("estado") == "listo" and not c.get("transcripcion"))
        if cortando or not sin_oir:
            fin_corte = None
        elif fin_corte is None:
            fin_corte = time.time()
        verificando = (not cortando and sin_oir and time.time() - fin_corte < 120)
        if not args.esperar or resp.get("estado") == "error" or not (cortando or verificando):
            break
        if verificando and ultimo != "verificando":
            print("… verificando %d clips" % sin_oir, flush=True)
            ultimo = "verificando"
            time.sleep(ESPERA_CADA)
            continue
        if verificando:
            time.sleep(ESPERA_CADA)
            continue
        if time.time() - desde > ESPERA_TOPE:
            print("✗ Tras %d minutos siguen %d clips cortando: vuelve a correr `estado %s --esperar` y, si no avanzan, avisa a IA Nomads."
                  % (ESPERA_TOPE // 60, cortando, args.id))
            return 1
        if cortando != ultimo:
            print("… cortando %d de %d clips" % (cortando, len(clips)), flush=True)
            ultimo = cortando
        time.sleep(ESPERA_CADA)

    print("Llamada %s · estado %s%s" % (args.id, resp.get("estado") or "?", " · paso %s" % resp["paso"] if resp.get("paso") else ""))
    if resp.get("estado") == "error":
        print("✗ La llamada quedó en error%s: reinténtala desde el módulo Testimonios." % (" (%s)" % resp["error"] if resp.get("error") else ""))
    if not clips:
        print("Todavía no tiene clips: arma el plan y mándalo con `testimonio.py enviar`.")
        return 0
    por_revisar = 0
    enviado = leer_json(os.path.join(carpeta, "enviado.json"), "enviado.json") or {}
    anunciado = enviado.get("cuidados") if isinstance(enviado, dict) and isinstance(enviado.get("cuidados"), dict) else {}
    for c in clips:
        cab = "── Clip %s · %s · «%s» · %s" % (c.get("n"), c.get("version") or "criterio", c.get("titulo") or "",
                                              ("%.1f s" % float(c["duracion"])) if isinstance(c.get("duracion"), (int, float)) else "sin duración")
        est = c.get("estado")
        if est == "cortando":
            print(cab + " · cortando")
            continue
        if est == "error":
            por_revisar += 1
            print(cab + " · ERROR")
            print("  ✗ el corte falló (%s): corrige ese clip y reenvíalo con --modo agregar" % (c.get("error") or "sin detalle"))
            continue
        veredicto, motivos = comparar(c.get("texto_esperado"), c.get("transcripcion"))
        reparto, nivel, motivo_voz = revisar_voces(c.get("voces"), anunciado.get("%s|%s" % (c.get("n"), c.get("version") or "criterio")))
        if nivel == "REVISAR":
            motivos = ([] if veredicto == "OK" else motivos) + [motivo_voz]
            veredicto = "REVISAR"
        print("%s · %s · %s" % (cab, est or "?", veredicto))
        print("  voces     %s" % reparto)
        if nivel == "AVISO":
            print("  AVISO " + motivo_voz)
        if veredicto != "OK":
            por_revisar += 1
            for m in motivos:
                print("  ✗ " + m)
            print("  esperado  %s" % (c.get("texto_esperado") or ""))
            print("  se oyó    %s" % (c.get("transcripcion") or ""))
        else:
            print("  ✓ " + motivos[0])
    listos = sum(1 for c in clips if c.get("estado") not in ("cortando", "error"))
    print()
    if cortando:
        print("Todavía se está cortando (%d): usa --esperar para aguardar y comparar." % cortando)
    if por_revisar:
        print("✗ %d de %d clips por revisar: corrige esos (un borde se mueve con `ajustar`, una voz ajena se quita partiendo el tramo) y reenvía SOLO esos con --modo agregar." % (por_revisar, len(clips)))
        return 2
    if not cortando:
        print("✓ %d clips verificados: lo que se oye coincide con lo planeado." % listos)
    return 0


# ── lista y contexto ──

def cmd_lista(args):
    ses = Sesion(args)
    resp = ses.api("skill-lista")
    filas = [t for t in resp.get("testimonios") or [] if isinstance(t, dict)]
    if not filas:
        print("No hay llamadas listas para cortar: la persona sube la llamada en el módulo Testimonios de la app y "
              "la nube la transcribe antes de que aparezca aquí.")
        return 0
    print("%-36s  %-9s  %8s  %5s  %-10s  %s" % ("id", "estado", "duración", "clips", "subida", "título"))
    for t in filas:
        titulo = str(t.get("titulo") or "sin título")
        if t.get("persona"):
            titulo += " · " + str(t["persona"])
        print("%-36s  %-9s  %8s  %5s  %-10s  %s" % (t.get("id"), t.get("estado") or "?", duracion_txt(t.get("duracion")),
                                                   t.get("clips_total") or 0, str(t.get("created_at") or "")[:10], titulo))
    print("Para cortar una: testimonio.py contexto <id>")
    return 0


def a_markdown(titulo, contenido):
    if isinstance(contenido, dict):
        cuerpo = "\n\n".join("## %s\n\n%s" % (k, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, indent=2))
                             for k, v in contenido.items())
    elif isinstance(contenido, str):
        cuerpo = contenido
    else:
        cuerpo = json.dumps(contenido, ensure_ascii=False, indent=2)
    cuerpo = cuerpo.strip()
    return ("# %s\n\n%s\n" % (titulo, cuerpo)) if titulo and not cuerpo.startswith("# ") else cuerpo + "\n"


def cmd_contexto(args):
    carpeta = carpeta_de(args)
    ses = Sesion(args)
    ses.recordar(carpeta)
    resp = ses.api("skill-contexto", id=args.id)
    t = resp.get("testimonio") or {}
    urls = resp.get("urls") or {}
    if not all(urls.get(k) for k in ("frases", "palabras", "silencios")):
        raise Fallo("La llamada está en «%s» y todavía no tiene transcripción para bajar: espera a que quede lista "
                    "en el módulo Testimonios y repite." % (t.get("estado") or "sin estado"))
    os.makedirs(carpeta, exist_ok=True)
    ses.guardar(carpeta)
    for clave, nombre in (("frases", "frases.txt"), ("palabras", "palabras.json"), ("silencios", "silencios.json")):
        datos = bajar(urls[clave], nombre)
        if nombre.endswith(".json"):
            try:
                json.loads(datos)
            except ValueError:
                raise Fallo("%s llegó dañado desde la bodega: vuelve a correr `contexto` y, si se repite, avisa a IA Nomads." % nombre)
        escribir(os.path.join(carpeta, nombre), datos)
    escribir(os.path.join(carpeta, "contexto.json"),
             json.dumps({k: v for k, v in resp.items() if k not in ("urls", "ok")}, ensure_ascii=False, indent=2) + "\n")

    criterio = resp.get("criterio") if isinstance(resp.get("criterio"), dict) else None
    hay_criterio = bool(criterio and str(criterio.get("contenido") or "").strip())
    producto = resp.get("producto") if isinstance(resp.get("producto"), dict) else None
    hay_producto = bool(producto and str(producto.get("contenido") or "").strip())
    textos = (
        ("criterio.md", a_markdown(criterio.get("nombre") or "Criterio de testimonios", criterio.get("contenido")) if hay_criterio else None),
        ("adn.md", a_markdown("", resp.get("adn")) if str(resp.get("adn") or "").strip() else None),
        # El brief del producto al que está asociado el criterio, si lo tiene.
        ("producto.md", a_markdown(producto.get("nombre") or "Producto", producto.get("contenido")) if hay_producto else None),
        ("guia.md", a_markdown("", t.get("guia")) if str(t.get("guia") or "").strip() else None),
    )
    for nombre, txt in textos:
        ruta = os.path.join(carpeta, nombre)
        if txt:
            escribir(ruta, txt)
        elif os.path.exists(ruta):
            os.remove(ruta)   # que una corrida vieja no deje un criterio o una guía que ya no existen

    palabras, sil, hay_sil = cargar(carpeta)
    reparto = voces_de(palabras, range(len(palabras)))
    with open(os.path.join(carpeta, "frases.txt"), encoding="utf-8", errors="replace") as f:
        lineas = sum(1 for _ in f)
    titulo = str(t.get("titulo") or "sin título") + (" · " + str(t["persona"]) if t.get("persona") else "")
    medida = "%sx%s" % (t.get("ancho"), t.get("alto")) if t.get("ancho") and t.get("alto") else "tamaño sin dato"
    clips = [c for c in resp.get("clips") or [] if isinstance(c, dict)]
    print("✓ Contexto de «%s»%s en %s" % (titulo, " (%s)" % resp["marca"] if resp.get("marca") else "", carpeta))
    print("  Llamada    %s · %s · %s" % (t.get("estado") or "?", duracion_txt(t.get("duracion") or palabras[-1].fin), medida))
    print("  Voces      %s%s" % (voces_txt(reparto, con_palabras=False),
                                 " · la nube separó %s" % t["voces"] if t.get("voces") not in (None, "", [], {}) else ""))
    if len(reparto) < 2:
        print("  AVISO      la transcripción no separó voces: lee «Cuando las voces no se distinguen» en recortes/METODO.md")
    if hay_criterio:
        print("  Criterio   «%s» → criterio.md" % (criterio.get("nombre") or "Criterio de testimonios"))
    else:
        print("  Criterio   NO HAY criterio de testimonios en esta cuenta: se corta con el método por defecto, se le dice "
              "a la persona y se le sugiere crearlo en ADN de Marca")
    print("  ADN        %s" % ("adn.md" if textos[1][1] else "no llegó ADN de marca"))
    print("  Producto   %s" % ("«%s» → producto.md" % (producto.get("nombre") or "Producto") if hay_producto
                               else "el criterio no está asociado a un producto: público, promesa y método salen del ADN"))
    print("  Guía       %s" % ("guia.md · HAY GUÍA: la versión criterio corta exactamente lo que dice" if textos[3][1]
                               else "sin guía para esta llamada"))
    if clips:
        prop = sum(1 for c in clips if c.get("version") == "propuesta")
        print("  Clips      ya tiene %d (%d criterio, %d propuesta): un envío nuevo pide --modo" % (len(clips), len(clips) - prop, prop))
    else:
        print("  Clips      ninguno todavía")
    print("  Archivos   frases.txt (%s intervenciones) · palabras.json (%s palabras) · silencios.json (%s silencios%s)" %
          (miles(lineas), miles(len(palabras)), miles(len(sil)), "" if hay_sil else ", sin medir"))
    print("  Sigue      lee completos criterio.md, producto.md, adn.md, guia.md y frases.txt (los que hayan llegado) antes de elegir nada")
    return 0


# ── Entrada ──

class Analizador(argparse.ArgumentParser):
    """Los errores de uso también salen en una línea y en español."""

    def error(self, message):
        m = message
        for ingles, casa in (("the following arguments are required:", "falta"), ("unrecognized arguments:", "sobra"),
                             ("expected one argument", "le falta su valor"), ("argument ", ""),
                             ("invalid choice:", "no vale"), ("choose from", "se elige entre"),
                             ("invalid float value:", "no es un número")):
            m = m.replace(ingles, casa)
        uso = " ".join(self.format_usage().replace("usage: ", "").split())
        print("✗ Así no se llama este comando (%s). Uso: %s" % (m.strip(), uso), file=sys.stderr)
        sys.exit(1)


def main(argv=None):
    comunes = argparse.ArgumentParser(add_help=False)
    comunes.add_argument("--client", default=argparse.SUPPRESS, metavar="<marca>")
    comunes.add_argument("--cuenta", default=argparse.SUPPRESS, metavar="<uuid>")
    comunes.add_argument("--dir", default=argparse.SUPPRESS, metavar="<carpeta>")
    p = Analizador(prog="testimonio.py", description="Recortes de testimonio (ver recortes/METODO.md).",
                   parents=[comunes])
    sub = p.add_subparsers(dest="cmd", metavar="<comando>")
    sub.add_parser("lista", parents=[comunes], help="llamadas listas para cortar").set_defaults(fn=cmd_lista)
    s = sub.add_parser("contexto", parents=[comunes], help="baja criterio, ADN, guía y transcripción")
    s.add_argument("id")
    s.set_defaults(fn=cmd_contexto)
    for nombre, fn, ayuda in (("palabras", cmd_palabras, "palabras con su segundo exacto entre dos tiempos"),
                              ("ajustar", cmd_ajustar, "entrada y salida exactas de un tramo")):
        s = sub.add_parser(nombre, parents=[comunes], help=ayuda)
        s.add_argument("id")
        s.add_argument("inicio")
        s.add_argument("fin")
        s.set_defaults(fn=fn)
    for nombre, fn, ayuda in (("validar", cmd_validar, "revisa el plan sin red"),
                              ("enviar", cmd_enviar, "valida y manda el plan a la nube")):
        s = sub.add_parser(nombre, parents=[comunes], help=ayuda)
        s.add_argument("id")
        s.add_argument("plan", metavar="plan.json")
        s.add_argument("--min", type=float, default=None, help="duración mínima en bruto (25)")
        s.add_argument("--max", type=float, default=None, help="duración máxima en bruto (55)")
        if nombre == "enviar":
            s.add_argument("--modo", choices=MODOS, default=None)
            s.add_argument("--forzar", action="store_true", help="envía aunque el método marque errores")
        s.set_defaults(fn=fn)
    s = sub.add_parser("estado", parents=[comunes], help="avance y verificación de los clips")
    s.add_argument("id")
    s.add_argument("--esperar", action="store_true")
    s.set_defaults(fn=cmd_estado)

    args = p.parse_args(argv)
    if not getattr(args, "fn", None):
        p.print_help()
        return 1
    try:
        return args.fn(args)
    except Fallo as e:
        print("✗ %s" % e, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("✗ Interrumpido.", file=sys.stderr)
        return 1
    except BrokenPipeError:
        # La salida se cerró antes de tiempo (por ejemplo, `| head`): no es un error.
        try:
            sys.stdout.close()
        except OSError:
            pass
        return 0


if __name__ == "__main__":
    sys.exit(main())
