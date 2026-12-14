"""
Genera `go-demos-tema-oscuro.user.css` a partir de `plantilla.css` y del CSS publicado de app.go-demos.com.

Flujo:
 1. Descarga las hojas de estilo de las pantallas listadas en PANTALLAS (no requieren sesión: el HTML
    inicial ya enlaza sus CSS) o lee una carpeta local con `--css <carpeta>`.
 2. Recorre cada regla del sitio (conservando @media/@supports) y, solo para las declaraciones de color
    claras (fondos, bordes) u oscuras (textos, iconos), emite la regla equivalente en oscuro.
 3. Inserta ese bloque en la plantilla (marcador `/*__GENERADO__*/`).

Las reglas generadas NO llevan `!important`: usan `[class*="Nombre"]`, que tiene la misma especificidad
que la clase original, así que los estados (activo, hover, error...) siguen ganando como en el sitio.

Uso (desde esta carpeta):
    python -I generar-reglas.py                  # descarga el CSS y regenera el .user.css
    python -I generar-reglas.py --css <carpeta>  # usa CSS ya descargado
"""

import colorsys
import re
import sys
import urllib.request
from pathlib import Path

BASE = "https://app.go-demos.com"
PANTALLAS = [
    "login", "dashboard", "dashboard/demoteca", "casting", "dashboard/compras", "dashboard/reels",
    "dashboard/graba-lo-que-quieras", "dashboard/go-manager", "dashboard/webinars", "mentorias",
    "complete-profile", "dashboard/proyectos", "dashboard/fechas",
]
LF = chr(10)  # salto de línea
LANDING = "https://go-demos.com"
# Páginas fijas de la landing; el resto (servicios, blog...) se descubre desde los enlaces internos de la portada.
LANDING_PAGINAS = ["", "planes/", "nosotros/", "blog/", "servicios/demoteca/", "servicios/go-casting/",
                   "servicios/go-manager/", "servicios/webinar/", "gocasting/", "demo", "promoweb"]
AQUI = Path(__file__).parent
PLANTILLA = AQUI / "plantilla.css"
SALIDA = AQUI / "go-demos-tema-oscuro.user.css"

# Colores de destino del tema.
SUPERFICIE = "#1f1c29"
SUPERFICIE_2 = "#2a2736"
SUPERFICIE_3 = "#33303f"
BORDE = "#3d3a4c"


# ---------------------------------------------------------------------------
# Colores
# ---------------------------------------------------------------------------


def parse_color(txt):
    """Devuelve (r, g, b, a) de un color hex/rgb/rgba/nombre simple, o None si no es un color plano."""
    t = txt.strip().lower()
    if t == "white":
        return (255, 255, 255, 1.0)
    if t == "black":
        return (0, 0, 0, 1.0)
    m = re.fullmatch(r"#([0-9a-f]{3,8})", t)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) == 6:
            h += "ff"
        if len(h) != 8:
            return None
        r, g, b, a = (int(h[i:i + 2], 16) for i in (0, 2, 4, 6))
        return (r, g, b, a / 255)
    m = re.fullmatch(r"rgba?\(\s*(\d+)\s*[, ]\s*(\d+)\s*[, ]\s*(\d+)\s*(?:[,/]\s*([0-9.]+%?))?\s*\)", t)
    if m:
        a = m.group(4)
        a = 1.0 if a is None else (float(a[:-1]) / 100 if a.endswith("%") else float(a))
        return (int(m.group(1)), int(m.group(2)), int(m.group(3)), a)
    return None


def lum(c):
    """Luminosidad relativa aproximada (0 negro, 1 blanco)."""
    return (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255


def hls(c):
    """Devuelve (h, l, s) del color."""
    return colorsys.rgb_to_hls(c[0] / 255, c[1] / 255, c[2] / 255)


def hexa(h, l, s):
    """Convierte HLS a #rrggbb."""
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


def rgba_blanco(a):
    """Blanco con transparencia."""
    return "rgba(255, 255, 255, %.2f)" % min(0.96, a)


def a_texto(c):
    """Equivalente claro de un color de texto/icono oscuro; None si ya es legible sobre fondo oscuro."""
    if lum(c) > 0.5:
        return None
    h, l, s = hls(c)
    if c[3] < 1:  # texto con transparencia (p. ej. rgba(0,0,0,.85)): se invierte a blanco translúcido
        return rgba_blanco(0.40 if c[3] <= 0.3 else c[3] + 0.05)
    if s < 0.25:  # gris/negro
        return "#f0eef7" if lum(c) < 0.1 else "#d9d6e4" if lum(c) < 0.3 else "#a9a6b8"
    if l < 0.4:  # color de marca demasiado oscuro (morado/verde profundo): se aclara conservando el tono
        return hexa(h, 0.78, min(s, 0.85))
    return None


def a_fondo(c):
    """Equivalente oscuro de un fondo claro opaco; None si no aplica (oscuro, de marca o translúcido)."""
    if c[3] < 0.9 or lum(c) < 0.7:
        return None
    h, l, s = hls(c)
    if s >= 0.25 and l < 0.93:  # pastel (lila, verde suave...): se oscurece conservando el tono
        return hexa(h, 0.17, min(s * 0.45, 0.4))
    if l > 0.97:
        return SUPERFICIE
    return SUPERFICIE_2 if l > 0.9 else SUPERFICIE_3


def a_borde(c):
    """Equivalente de un borde claro u oscuro translúcido."""
    if c[3] < 1 and lum(c) < 0.3:
        return rgba_blanco(min(0.25, c[3] + 0.05))
    if c[3] < 0.9 or lum(c) < 0.6:
        return None
    h, l, s = hls(c)
    return hexa(h, 0.28, min(s * 0.3, 0.3))


def a_trazo(c):
    """Equivalente de un trazo SVG: gris muy claro (pistas de gráficos) pasa a oscuro; negro pasa a claro."""
    h, l, s = hls(c)
    if c[3] == 1 and s < 0.15 and 0.85 < l < 0.99:
        return "#3d3a4c"
    return a_texto(c)


# Reemplaza cada color plano dentro de un valor (por ejemplo, las paradas de un degradado).
RE_COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|\bwhite\b")


def map_valor(valor, fn):
    """Aplica `fn` a cada color del valor. Devuelve el valor nuevo o None si nada cambió."""
    cambio = False

    def sub(m):
        nonlocal cambio
        c = parse_color(m.group(0))
        nuevo = fn(c) if c else None
        if nuevo:
            cambio = True
            return nuevo
        return m.group(0)

    res = RE_COLOR.sub(sub, valor)
    return res if cambio else None


def declaraciones(prop, valor):
    """Devuelve las declaraciones oscuras equivalentes a (prop, valor) o una lista vacía."""
    v = valor.replace("!important", "").strip()
    # --Primary-10 es un morado profundo: sirve de fondo (con texto blanco) y de color de texto; solo el texto se aclara.
    if prop in ("color", "fill") and re.match(r"var\(--Primary-10", v):
        return [(prop, "#d9c6ff")]
    if "var(" in v and "gradient" not in v:
        return []  # los valores con variables ya los cubre la plantilla (:root)
    if prop in ("color", "fill", "caret-color", "text-decoration-color"):
        n = map_valor(v, a_texto)
        return [(prop, n)] if n else []
    if prop == "stroke":
        n = map_valor(v, a_trazo)
        return [(prop, n)] if n else []
    if prop in ("background", "background-color", "background-image"):
        if "url(" in v:
            return []
        n = map_valor(v, a_fondo)
        return [(prop, n)] if n else []
    if prop.startswith("border") or prop == "outline":
        if prop in ("border-radius", "border-width", "border-style", "border-spacing", "border-collapse"):
            return []
        if prop.endswith("radius"):
            return []
        n = map_valor(v, a_borde)
        if not n:
            return []
        destino = prop if prop.endswith("-color") else prop + "-color"
        # En atajos (`border: 1px solid #ddd`) solo se emite el color; ancho y estilo los conserva el sitio.
        colores = RE_COLOR.findall(n)
        return [(destino, colores[-1])] if colores else []
    return []


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------


def clases_modulo(sel):
    """Cambia `.Nombre_clase__hash` por `[class*="Nombre_clase"]` (el hash cambia entre despliegues)."""
    return re.sub(r"\.([A-Za-z0-9]+_[A-Za-z0-9_]+?)__[A-Za-z0-9_-]{5}(?![A-Za-z0-9_-])", r'[class*="\1"]', sel)


def bloques(texto, prefijo=None):
    """Recorre el CSS devolviendo (prefijo @media/@supports, selector, cuerpo) en orden de aparición."""
    i, n = 0, len(texto)
    while i < n:
        j = texto.find("{", i)
        if j < 0:
            break
        cabecera = texto[i:j].strip()
        if ";" in cabecera:
            cabecera = cabecera.split(";")[-1].strip()
        prof, k = 1, j + 1
        while k < n and prof:
            prof += {"{": 1, "}": -1}.get(texto[k], 0)
            k += 1
        interior = texto[j + 1:k - 1]
        if cabecera.startswith("@"):
            if cabecera.startswith(("@media", "@supports")):
                yield from bloques(interior, cabecera)
            elif cabecera.startswith("@layer"):
                yield from bloques(interior, prefijo)
        else:
            yield prefijo, cabecera, interior
        i = k


def generar(css):
    """Devuelve el bloque de reglas oscuras generado a partir del CSS completo del sitio."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    salida, vistos = [], set()
    for prefijo, sel_raw, cuerpo in bloques(css):
        if sel_raw.startswith("@") or "::" in sel_raw.replace("::placeholder", "") or ":before" in sel_raw or ":after" in sel_raw:
            continue  # los pseudoelementos (perillas, marcas) suelen necesitar su color claro original
        sels = [clases_modulo(s.strip()) for s in sel_raw.split(",") if len(s.strip()) < 140]
        if not sels or any(s.startswith((":", "*", "html", "body")) for s in sels):
            continue
        decls = []
        for d in re.split(r";(?![^(]*\))", cuerpo):
            if ":" not in d:
                continue
            prop, _, valor = d.partition(":")
            decls += declaraciones(prop.strip().lower(), valor)
        if not decls:
            continue
        regla = ",\n".join(sels) + " { " + " ".join("%s: %s;" % x for x in dict(decls).items()) + " }"
        clave = (prefijo, regla)
        if clave in vistos:
            continue
        vistos.add(clave)
        salida.append((prefijo, regla))
    # Se emite en orden de aparición, envolviendo en su @media cuando corresponde.
    texto = []
    for prefijo, regla in salida:
        texto.append(("%s { %s }" % (prefijo, regla)) if prefijo else regla)
    return "\n".join(texto)


def leer(url):
    """Descarga una URL como texto; devuelve None si no responde."""
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        return urllib.request.urlopen(req, timeout=30).read().decode("utf8", "ignore")
    except OSError:
        return None


def descargar(base, pantallas, patron, descubrir=False):
    """
    Descarga el CSS de un sitio y lo devuelve concatenado. Por cada pantalla toma:
     1. las hojas enlazadas que coinciden con `patron`;
     2. los bloques <style> en línea (Astro deja allí el CSS propio de cada página, p. ej. Planes y Demoteca).
    Con `descubrir`, además sigue los enlaces internos de la portada para sumar pantallas nuevas.
    """
    if descubrir:
        portada = leer(base + "/") or ""
        for ruta in re.findall(r'href="(/[^"#?]*)"', portada):
            ruta = ruta.lstrip("/")
            if "." not in ruta.split("/")[-1] and ruta not in pantallas:
                pantallas = pantallas + [ruta]
    nombres, en_linea = [], []
    for p in pantallas:
        html = leer("%s/%s" % (base, p))
        if html is None:
            print("Pantalla omitida (no responde): %s" % p)
            continue
        for h in re.findall(patron, html):
            if h not in nombres:
                nombres.append(h)
        for bloque in re.findall(r"<style[^>]*>(.*?)</style>", html, re.S):
            if bloque not in en_linea:
                en_linea.append(bloque)
    partes = []
    for h in nombres:
        partes.append(leer("%s/%s" % (base, h.lstrip("/"))) or "")
    partes += en_linea
    print("%s: %d hojas y %d bloques en línea" % (base, len(nombres), len(en_linea)))
    return LF.join(partes)


def indentar(bloque):
    """Indenta el bloque para que encaje dentro del @-moz-document de la plantilla."""
    return LF.join("    " + linea for linea in bloque.splitlines())


def main():
    # App: las hojas están en /_next/static/css/ (Next.js). Landing: /_astro/*.css (Astro).
    if "--css" in sys.argv:
        carpeta = Path(sys.argv[sys.argv.index("--css") + 1])
        css_app = LF.join(f.read_text(encoding="utf8") for f in sorted(carpeta.glob("*.css")))
    else:
        css_app = descargar(BASE, PANTALLAS, r"_next/static/css/[a-f0-9]+\.css")
    css_land = descargar(LANDING, LANDING_PAGINAS, r"/_astro/[A-Za-z0-9_.-]+\.css", descubrir=True)
    plantilla = PLANTILLA.read_text(encoding="utf8")
    plantilla = plantilla.replace("/*__GENERADO__*/", indentar(generar(css_app)))
    plantilla = plantilla.replace("/*__GENERADO_LANDING__*/", indentar(generar(css_land)))
    SALIDA.write_text(plantilla, encoding="utf8")
    print("Escrito %s" % SALIDA.name)


if __name__ == "__main__":
    main()
