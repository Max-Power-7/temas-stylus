# Tema oscuro para Google Docs y Sheets (Stylus)

Un solo archivo que oscurece todo `docs.google.com`: Documentos, Hojas de cálculo, Presentaciones y Formularios.

- `google-docs-tema-oscuro.user.css`: el archivo para instalar en Stylus. Está escrito a mano (no se genera).

## Instalar

En Stylus: **Escribir estilo** (o _Crear estilo_) → pegar el contenido de `google-docs-tema-oscuro.user.css` → guardar. Stylus debe tener activado el sitio `docs.google.com`.

## Decisiones

- **Sin filtro sobre la página entera.** Un `filter: invert()` en `html` obliga al navegador a repintar todo al desplazarse y es lo que más ralentiza. Aquí el filtro solo va sobre los canvas del documento y de la cuadrícula de Sheets.
- **Sin JavaScript.** El tema solo añade CSS; no observa la página ni consulta nada.
- **`!important` en la cabecera y los menús.** Google escribe estilos en línea en varios bloques; sin él el tema pierde contra esos estilos.
- **Colores:** base negra azulada y celeste como acento (sin rosas ni turquesa dominante). Los valores están en `html:root`, arriba del archivo.

## Qué cubre

| Zona | Cómo se oscurece |
| --- | --- |
| Cabecera, menús, barra de herramientas, barra de fórmulas | Fondo y texto por selectores directos |
| Hoja del documento (Docs) | Fondo del bloque de la hoja + canvas invertido |
| Cuadrícula (Sheets) | Canvas invertido |
| Pestañas de hojas y barra inferior | Fondo y pestaña activa con borde celeste |
| Menús, globos de ayuda, cuadros de diálogo, botones, campos | Componentes de Google (clases `goog-*`, `modal-dialog`, `jfk-*`) |
| Barras de desplazamiento | `scrollbar-color` |

## Limitaciones

- **Imágenes insertadas** en documentos y hojas se invierten junto con el canvas. Es el precio de no usar un filtro global; si molesta, se puede excluir con una regla específica cuando se sepa qué clase las contiene.
- **Google cambia sus clases con frecuencia.** Si algo vuelve a salir claro, casi siempre es un selector que dejó de existir.
- **Presentaciones y Formularios** no se verificaron con más detalle: pueden quedar zonas claras (miniaturas, editor de preguntas).

## Estado de verificación

- Sintaxis CSS revisada (llaves y bloques `@-moz-document`).
- **No verificado** en una cuenta real: el sitio exige iniciar sesión y no se pudo renderizar aquí. Las clases de Google citadas son las habituales, pero hay que comprobarlas en un documento y una hoja reales.

## Cómo reportar lo que sigue claro

Abrir un documento o una hoja, pulsar F12, ir a la pestaña **Consola** y pegar:

```js
[...document.querySelectorAll("body *")]
    .filter((e) => {
        const m = getComputedStyle(e).backgroundColor.match(/\d+/g);
        return m && m.length >= 3 && (+m[0] + +m[1] + +m[2]) / 3 > 200;
    })
    .slice(0, 60)
    .map((e) => e.tagName.toLowerCase() + " ." + (e.getAttribute("class") || "").slice(0, 80));
```

Muestra los elementos con fondo claro que todavía quedan. Con esa lista se ajustan los selectores del tema.
