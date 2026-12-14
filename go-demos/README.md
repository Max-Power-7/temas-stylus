# Tema oscuro para Go Demos (Stylus)

Un solo archivo con dos secciones: la **app** (`app.go-demos.com`, Next.js) y la **landing** (`go-demos.com`, Astro). Cada una usa su propio `@-moz-document url-prefix(...)`.

- `go-demos-tema-oscuro.user.css`: el archivo que se instala en Stylus (generado, no editar a mano).
- `plantilla.css`: variables, ajustes manuales y el marcador `/*__GENERADO__*/`.
- `generar-reglas.py`: descarga el CSS publicado de la app y de la landing (no requiere sesión), convierte cada fondo claro, borde claro y texto oscuro a su equivalente oscuro y rellena la plantilla.

## Regenerar (cuando el sitio cambie o aparezca una pantalla clara)

```powershell
python -I generar-reglas.py   # desde temas-stylus\go-demos\
```

Solo usa la biblioteca estándar de Python 3 y necesita internet. Además de las hojas enlazadas, lee los bloques `<style>` en línea de cada página de la landing (Astro deja ahí el CSS propio de Planes, Demoteca, etc.) y descubre páginas nuevas desde los enlaces de la portada.

Después, importar `go-demos-tema-oscuro.user.css` en Stylus (o pegar su contenido). Para sumar pantallas de la app, agregar su ruta a `PANTALLAS` en el script.

## Decisiones

- Las reglas generadas no usan `!important` y reemplazan `.Clase__hash` por `[class*="Clase"]` (el hash cambia entre despliegues), con la misma especificidad: los estados del sitio (activo, hover, error) siguen funcionando.
- Los pseudoelementos `::before/::after` no se tocan (perillas de toggle, marcas de casilla).
- `--Primary-10` no se redefine: es fondo morado profundo en varios títulos; solo sus usos como color de texto se aclaran.
- La landing usa variables semánticas (`--paper`, `--card`, `--text`, `--ink`...): se redefinen en `plantilla.css`, y el generador cubre además sus colores escritos a mano. Se verificó renderizando la página real en Edge de arriba abajo.
- `/gocasting/` usa variables propias (`--clr-*`) y un `body:before` fijo con base lila para todo el fondo; se redefinen a mano en la plantilla porque el generador no toca pseudoelementos.
- Limitación: las pantallas internas requieren sesión, así que se verificó con una maqueta del HTML de Demoteca pegado por el usuario y no con la app real.
