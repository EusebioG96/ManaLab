# Herramientas de la web

## Las páginas se generan desde plantillas (ML-197)

Los `.html` del repositorio **no se editan a mano**: salen de `plantillas/` con `tools/construir_web.py`.
`tools/test_construir_web.py` falla si un `.html` no coincide con lo que generan las plantillas.

| Qué | Dónde |
| --- | --- |
| Contenido de cada página (cabecera `<head>`, texto, scripts) | `plantillas/paginas/<ruta>.pagina`, que se publica en `<ruta>.html` |
| Cabecera de la web (`cabecera_en`, `_es`, `_pt`, `_ja`, `_guia`) | `plantillas/cabecera_<idioma>.tpl` |
| Pie de la web (`pie_en`, `_es`, `_pt`, `_ja`, `_guia`) | `plantillas/pie_<idioma>.tpl` |
| CSS (`css_sitio`, `css_seguridad`, `css_guia`, `css_privacidad`) | `plantillas/css_<grupo>.tpl` |
| CSS de la cabecera (una sola copia; la insertan `css_sitio` y `css_seguridad` con una línea `{{> css_cabecera}}`) | `plantillas/css_cabecera.tpl` |

Una página inserta una plantilla con `{{> pie_es}}`. Si las páginas de un mismo grupo difieren en alguna
parte (por ejemplo, el enlace de «Preguntas» del pie, o una regla de CSS propia de la portada), esa parte es un
**hueco** `{{@N}}` en la plantilla, con sus variantes en `plantillas/<plantilla>/N.<variante>.txt`; la página elige
la variante con `{{> pie_es 2=b}}` (sin indicar nada, la `a`).

### Cambiar un enlace del pie

1. Edita el pie del idioma: `plantillas/pie_es.tpl` (o `pie_en.tpl`, `pie_pt.tpl`, `pie_ja.tpl`, `pie_guia.tpl`).
   Si el enlace está en un hueco, edita su variante en `plantillas/pie_es/N.<variante>.txt`.
2. Regenera: `python3 tools/construir_web.py`.
3. Comprueba: `python3 tools/test_construir_web.py` y `python3 tools/seo_check.py`.
4. Haz commit de las plantillas **y** de los `.html` que hayan cambiado.

`python3 tools/construir_web.py --comprobar` dice qué páginas están desactualizadas sin escribir nada.

### Cambiar un enlace de la cabecera (ML-272)

La cabecera (`cabecera_es`, `_en`, `_pt`, `_ja`) lleva dos copias de los enlaces de sección y de los botones de idioma:
la fila de escritorio y, al final, el menú de teléfono `<details class="menu">` (sin JavaScript, solo visible por debajo de
900 px). Si cambias un enlace, cámbialo en las dos copias de la misma variante; `tools/test_linea_visual_base.py` falla si
no coinciden. La copia del menú no lleva `id`.

### Enlaces de Metafy (ML-274)

Los enlaces de Metafy salen solo de `contenido.json` (`enlace_suscripcion_ia` y `enlace_apoyo_metafy`; ver `docs/contenido_remoto.md`).
En una página se escriben como bloques, no como enlaces:

- `{{SUSCRIPCION_IA clase="" estilo="" medicion="metafy-ia-es" texto="…" pronto="…"}}`: con enlace, el botón de suscripción;
  sin enlace, el texto `pronto` (sin enlace, nunca un botón muerto).
- `{{APOYO_METAFY eti="…" titulo="…" texto="…" boton="…" medicion="…"}}`: el bloque «Apoya el proyecto» con el botón grande
  `.b-metafy` y el logotipo `img/metafy.svg`; sin enlace no genera nada.

Para poner un enlace: edita `contenido.json`, ejecuta `python3 tools/construir_web.py` y haz commit de los `.html`.

### Enlaces de ManaTraders

Salen de `tienda_mazos.enlaces` en `contenido.json`, los mismos del botón de la app. En una página se escribe un tramo
`{{TIENDA:es}}…{{URL_TIENDA}}…{{/TIENDA}}`: `{{URL_TIENDA}}` es el enlace de ese idioma o, si falta, el de respaldo; sin ninguno, el tramo
entero no se genera. No depende de `activo`, que es solo de la app. Los clics van con `{{EVENTO:manatraders}}` (p. ej.
`manatraders-portada-es`) y el enlace lleva siempre `rel="sponsored"` y el aviso de afiliado al lado. `tools/test_tienda_mazos.py` lo vigila.

### Eventos de descarga de GoatCounter (ML-280)

Cada botón de descarga envía un evento propio: `<tipo>-<página>-<idioma>[-<posición>]` (tipo `descarga`, `descarga-movil` o
`compartir-movil`; p. ej. `descarga-portada-es-hero`, `descarga-magic-online-en`, `compartir-movil-coaches-pt`). En las plantillas no
se escribe el nombre: se pone `{{EVENTO:descarga}}` o `{{EVENTO:descarga:hero}}` (con posición si la página tiene varios botones) y
`construir_web.py` lo completa con la página y el idioma de la ruta. `tools/test_eventos_descarga.py` vigila el patrón y que no se repita ningún nombre.

### Páginas para los alumnos de un coach (ML-555)

`/c/<id>/` es la página que un coach manda a sus alumnos antes de la primera clase. Las tres salen de `plantillas/coach/coach.tpl` y de la lista
`COACHES` de `tools/construir_coaches.py` (no tienen `.pagina`). Para añadir un coach: una línea en `COACHES` con su id (solo minúsculas y cifras),
nombre e idioma, `python3 tools/construir_web.py` y commit del `.html` nuevo. Si su idioma no está en `TEXTOS`, hay que escribir también los textos.

Llevan `noindex`, no van en el sitemap, no tienen anuncio y ninguna página las enlaza. Sin logo ni foto del coach hasta que él dé su OK. Eventos, sin
idioma: `descarga-coach-<id>`, `descarga-movil-coach-<id>`, `compartir-movil-coach-<id>` y `descarga-repetida-coach-<id>`; `origen.js` les añade el
origen como a los demás (p. ej. `descarga-coach-palhares-ref-metafy`). Lo vigila `tools/test_paginas_coach.py`.

### Aviso tras pulsar «Descargar» (ML-503)

En ordenador, el primer clic en un botón de descarga (`a[data-descarga][data-goatcounter-click]`, sin la caja de teléfono) baja el ZIP y cuenta
`descarga-*` como siempre, y además muestra una tarjeta fija abajo a la derecha con los pasos para abrir el programa. Los clics siguientes (en
cualquier botón, con el aviso abierto o cerrado, también ctrl+clic y botón central) no descargan ni cuentan: devuelven el aviso, le llevan el foco y
lo resaltan. «Descargar de nuevo», dentro de la tarjeta, baja el ZIP y envía `descarga-repetida-<página>-<idioma>` (+ origen); las repeticiones
salen en su propio prefijo en `metricas_semanales.py` y no se suman a las descargas. El estado vive en una variable de la página: no se guarda nada.

- La plantilla es `plantillas/aviso_descarga.tpl` (con su `<style>`). **No va en ninguna `.pagina`**: `construir_web.py` (`aplicar_aviso_descarga`) la
  inserta sola, justo antes de `/descarga.js`, en toda página con `id="enlace-descarga"`; así las portadas nuevas la heredan sin tocarlas.
- Los textos por idioma están en `TEXTOS_AVISO` (en, es, pt, ja); un idioma sin textos hace fallar la generación. Título, enlace y «cerrar»
  son de Marketing (15/12). Los pasos 1 y 2 son los de la portada y el 3 la frase final de la nota de la página interior, letra por letra.
- La lógica está en `descarga.js` (bloque «aviso tras pulsar»). Para el segundo clic se para el evento en captura sobre `document` (`count.js` escucha en
  el propio botón); `origen.js` también captura ahí: usar solo `stopPropagation`. Si el aviso falla, no se para ningún clic.
- Pruebas: `tools/test_aviso_descarga.py` (estáticas y con Playwright; GitHub se intercepta).

### Origen de la visita y métricas semanales (ML-379, ML-551)

`origen.js` añade al final de los eventos `descarga-*`, `correo-movil-*` y `compartir-movil-*` de dónde vino la visita: `-utm-<campaña>` o, si la
dirección no trae campaña, `-ref-<clase>` (`x`, `google`, `metafy`, `instagram`, `chatgpt`, `ia`, `bing`, `buscador`, `youtube`, `twitch`, `reddit`,
`note`, `mtgwiki`, `fandom`, `directo` u `otro`). Un dominio nuevo se añade a `DOMINIOS` (o a `APPS`, si es una app de Android) y su caso a `CLASES`
en `tools/test_origen_eventos.py`; sin el caso, el test falla.

`metricas_semanales.py` agrupa los eventos por prefijo (`GRUPOS_EVENTOS`): `descarga_clics`, `descarga_repetida`, `descarga_movil` (incluido en
`descarga_clics`) y `caja_movil`, con su desglose por origen. GoatCounter no lista los eventos sin token, así que hoy el resumen no trae los que
llevan origen. Descargas nuevas estimadas = ZIP de la semana menos `.sha256` de la semana. Este repositorio y `historico.json` son públicos:
aquí no va ninguna clave ni cifra de usuarios de la app.

### Enlace por correo en el teléfono (ML-295)

Las cuatro portadas llevan en su `<template id="bloque-movil">` la marca `{{CORREO_MOVIL txt="…"}}`. Con `URL_ENLACE_CORREO = ""` en
`tools/construir_web.py` (el valor actual) genera el párrafo de siempre; con la dirección del servidor (`POST /enlace-descarga`, ver
`servidor_ia/LEEME.txt` del repositorio de la app) genera el campo de correo con los textos de `TEXTOS_CORREO`. Para activarlo: pon la
dirección, `python3 tools/construir_web.py` y commit de los `.html`. Evento: `correo-movil-portada-<idioma>`. Lo vigila `tools/test_correo_movil.py`.

### Capturas de la app por idioma (ML-468)

Las plantillas citan las capturas inglesas (`img/en_<nombre>.webp|jpg`). Al generar una página en otro idioma, `construir_web.py` las cambia por
`img/<idioma>_<nombre>` si existen sus dos formatos; si falta alguno, se queda la inglesa. Las de la 3.2 (22/12/2026, nueve idiomas, con cartas de
Scryfall) se hicieron con `tools/capturas_web/` del repositorio de la app; `web_medios.py` las dibuja con cartas de relleno: no lo uses para
estas. Las guías usan `guia/img/<idioma>_<nombre>.jpg`. Lo vigila `tools/test_capturas_idioma.py`. Los vídeos siguen en inglés.

### Versión y enlaces de descarga

`version.json` es la única fuente de la versión actual. Las plantillas y páginas no llevan números de versión: donde
hace falta «la versión actual» (texto `<span data-version>`, enlaces `releases/download/vX.Y.Z/ManaLab-X.Y.Z-portable.zip`,
manual `ManaLab-manual-en.pdf`, `softwareVersion` del JSON-LD) escriben `{{VERSION}}`, y `construir_web.py` lo sustituye
por el campo `version` de `version.json`. Las menciones a versiones pasadas (historial de novedades) se escriben tal cual.

`tools/generar_version_json.py` (workflow `version_json.yml`, al publicar una release) escribe `version.json` y regenera
las 31 páginas; el workflow hace commit de `version.json` y de los `.html` que cambian. Nunca se editan plantillas para
subir de versión. `tools/test_version_unica.py` falla si alguna página trae una versión de descarga distinta de la actual.

### Fecha de las guías de consejos (ML-556)

Las cuatro páginas `/mtg-arena-play-draw-win-rate/`, `/mtg-win-rate-sample-size/` y sus versiones en `/ja/` llevan la fecha del día en que se despliegan. Está en
un solo sitio: `FECHA_GUIAS_CONSEJOS` (`AAAA-MM-DD`) en `tools/construir_web.py`. Si se publican otro día: cambia esa línea, ejecuta
`python3 tools/construir_web.py` y haz commit de los `.html`. De ella salen «Updated …», «更新日 …» y las fechas del JSON-LD; los tests la leen de ahí. El
`<lastmod>` del sitemap es aparte: lo pone el generador con la fecha del último commit de cada página, como en el resto de la web.

## Ver la web sin desplegarla (ML-329)

Para ver los cambios en el navegador sin publicar nada:

- **Windows**: doble clic en `tools/ver_web.bat`. Si no hay Python, dice cómo instalarlo y espera una tecla.
- **Cualquier sistema**: `python3 tools/vista_previa.py` (Python 3.10 o posterior, sin instalar nada más).

Sirve la raíz del repositorio en `http://localhost:8000` (si el puerto está ocupado, el siguiente libre), escribe las direcciones de las páginas
principales (portadas, Learn en sus cuatro idiomas, privacidad y seguridad) y abre la portada. Para y cierra con Ctrl+C.

| Opción | Qué hace |
| --- | --- |
| `--construir` | antes de servir, ejecuta `tools/construir_web.py` (si has tocado plantillas) |
| `--puerto N` | empieza a buscar puerto por el N |
| `--sin-abrir` | no abre el navegador |

Se comporta como GitHub Pages: `/carpeta/` da `carpeta/index.html`, `/carpeta` redirige a `/carpeta/` y una ruta que no existe da la 404 de
`404.html`. Solo escucha en tu equipo y no sirve nada fuera de la carpeta del repositorio ni `.git`.

Dos diferencias con la web publicada:

- **Learn usa la copia `learn/guias.json`**: el servidor de guías solo da permiso (CORS) a `https://manalab.es`, así que desde `localhost`
  la petición falla y `learn.js` pinta la lista guardada en el repositorio (la que deja `tools/actualizar_guias_web.py`).
- **MDN puede no servir anuncio en `localhost`**: entonces el hueco enseña el anuncio de casa, el que lleva a Learn, que es lo que verías si MDN no tuviera anuncio.

Lo prueba `tools/test_vista_previa.py`.

## Comprobaciones

`python3 tools/seo_check.py` y `for t in tools/test_*.py; do python3 "$t"; done`.

### Portada y novedades de la 3.0 (ML-281)

- **Aviso de versión** (`<div class="aviso-version">` arriba de las cuatro portadas): se cambia a mano en `plantillas/paginas/{,es/,pt/,ja/}index.pagina`.
  pt y ja enlazan a las novedades en inglés (`/novedades/`), porque no hay novedades en su idioma.
- **Vídeo del lanzamiento**: `tools/construir_web.py` (`VIDEO_LANZAMIENTO`, `POSTER_LANZAMIENTO`). Cuando existan los dos archivos
  `video/manalab-3.0.mp4` y `video/manalab-3.0-poster.jpg`, las cuatro portadas los usan en el héroe (solo MP4, sin WebM) al regenerar; no hay
  que tocar plantillas. Mientras falte alguno, se queda el vídeo actual (`video/hero/`). Para activarlo: subir los dos archivos y ejecutar
  `python3 tools/construir_web.py`.
- **Cita de Luis Salvatto** (portadas en inglés y español): `MOSTRAR_CITA_SALVATTO` en `tools/construir_web.py`, **apagado**. Apagado no hay
  ni rastro en el HTML. Para encenderlo: ponerlo en `True`, rellenar `ENLACE_CITA_SALVATTO` con la dirección https de su post (vacío = la
  firma sale sin enlace) y regenerar.
- **Conexiones de la app** (`/safety/`, `/es/seguridad/`, `/privacy/`): `tools/test_conexiones_listadas.py` lleva la lista de hosts de la app;
  si la app habla con un host nuevo, se añade ahí y a las páginas.

### Página «Learn» (ML-324, WEB-08)

- **Páginas**: `/learn/`, `/es/aprender/`, `/pt/aprender/`, `/ja/learn/` (`plantillas/paginas/.../*.pagina`, textos en `tools/construir_learn.py`).
- **Lista de guías**: `python3 tools/actualizar_guias_web.py` descarga la del servidor, la valida (`tools/guias_web.py`) y guarda `learn/guias.json`;
  después `python3 tools/construir_web.py` escribe las 24 primeras en el HTML. `construir_web.py` nunca toca la red. En el navegador,
  `learn/learn.js` pide la lista al servidor, si falla usa `/learn/guias.json` y, si también falla, deja el HTML.
- **Destacados**: salen de `contenido.json` (`destacados`, campos `frase` y `fondo` opcionales; ver `docs/contenido_remoto.md`). Sin destacados no hay
  banner ni barra.
- **Textos pendientes de Eusebio**: `python3 tools/pendientes_eusebio.py` lista las marcas `PENDIENTE-EUSEBIO`; sale con 1 mientras haya alguna.
  Para publicar, `MANALAB_PUBLICAR=1 python3 -m pytest tools/test_pagina_learn.py` debe pasar.
- **Pruebas**: `test_pagina_learn.py` (páginas y construcción), `test_pagina_learn_validacion.py` (Python y JS validan igual; necesita `node`),
  `test_pagina_learn_navegador.py` (Chromium con Playwright; se salta si no está).

### Página que abre una partida `.manalab` (ML-553)

- **Páginas**: `/replay/`, `/es/repeticion/`, `/ja/replay/`, `/pt/replay/`. Sus `.pagina` **no se editan**: salen de `plantillas/repeticion/` y de los textos de
  `tools/construir_repeticion.py`. Los textos del visor están en `replay/textos.js`.
- **El programa** (`replay/`), en el orden en que se carga: `lineas.js` (una línea de la cronología → evento cerrado), `validar.js` (una partida del archivo → el objeto
  del visor), `leer.js` (el archivo → sus partidas, con los topes), `pasos.js` (el cálculo), `cartas.js`, `frases.js`, `mesa.js` y `visor.js` (el dibujo), `contar.js` y
  `pagina.js`. El visor solo recibe partidas validadas: `ManaLabRepeticion.visor.montar(hueco, {partida, idioma})`.
- **Seguridad**: el archivo es de un desconocido. Nada de `innerHTML` (la CSP lo impide con Trusted Types), ni guiones de terceros, ni anuncio, ni `count.js`. El texto de una
  línea no se enseña nunca; los jugadores salen como «Tú» y «Rival». La CSP la escribe `construir_web.py` al final, con la huella de cada `<style>`.
- **Visitas y eventos**: los envía `contar.js` con una imagen: la ruta de la página, `repeticion-abierta-<idioma>`, `repeticion-ejemplo-<n>` y los de descarga con su origen.
- **Partidas de ejemplo**: se añaden a `plantillas/repeticion/ejemplos.json` (el formato, en la cabecera de `construir_repeticion.py`), se genera la web y salen su página en los
  cuatro idiomas, su tarjeta en la principal y su entrada en el sitemap. Con la lista vacía no se genera nada.
- **Publicar un ejemplo**: `python3 tools/publicar_ejemplo.py partida.manalab` (un solo match). Lo limpia por lista de permitidos (nombres, notas,
  coach, mazos y chat fuera), se niega si queda algún nombre, hace su imagen con Playwright, lo apunta en `ejemplos.json` y regenera la web.
  `--slug`, `--nombre` e `--imagen` para cambiar lo que sale solo. Después, commit. Se quita borrando su entrada y regenerando.
- **Pruebas**: `test_repeticion_paginas.py` (estáticas) y `test_repeticion_navegador.py` (los motores que tenga Playwright; tarda unos cuatro minutos), con las partidas
  inventadas de `partidas_de_prueba.py`.

### Huecos de anuncio de MDN (ML-325, WEB-09)

- **Dónde van**: en la plantilla de cada página con anuncio, la marca `{{HUECO_MDN}}` (en una línea, entre dos `<section>`). `tools/construir_mdn.py` la cambia por el
  `<aside class="hueco-mdn">` en el idioma de la página (etiqueta Publicidad / Advertisement / Publicidade / 広告 y anuncio de casa que lleva a Learn) y, si la página
  tiene algún hueco, añade **una vez** antes de `</body>` el script de MDN (`async`) y `/huecos_mdn.js`. Sin marcas no hay ni hueco ni script.
- **La regla** (portadas y coaches 2, Magic Online, overlay, novedades y registro detallado 1, Learn 2): primer hueco tras la primera sección que termina a 560 px o más
  (tras la franja de datos en las portadas); segundo, solo con 7 secciones o más sin contar la primera, justo antes de «Preguntas». Nunca antes del botón de descarga.
  En Learn, `{{HUECO_MDN}}` tras el paginador y, dentro de la rejilla, uno tras la octava guía que pone `construir_learn.py` (y `learn.js` conserva al repintar, solo si
  hay más de ocho guías en la página).
- **Estilos**: salen de `plantillas/mdn/huecos.css` y `construir_mdn.py` los añade (en un `<style>` antes de `</head>`) solo a las páginas con hueco; las demás no los cargan.
- **Evento de clic del anuncio de casa**: `anuncio-casa-<página>-<idioma>-<1|2>` (el número es el orden del hueco en la página), como los botones de descarga.
- **Sin anuncio** (la construcción falla si llevan la marca): `guia/*`, `/privacy/`, `/safety/`, `/es/seguridad/`, `404.html` y `/anuncio/` (que carga el script a su manera).
- **Tamaño**: `.hm-caja` reserva 300x250 y, si el hueco mide 728 px o más (`@container`), 728x90; MDN elige `rectangle` o `leaderboard` por ese mismo ancho.
- **Si MDN no pone nada** (`data-mdn-state="empty"`), no llega (script bloqueado) o no responde en `PLAZO_MDN_MS`, se ve el anuncio de casa; sin JavaScript también.
- **Pruebas**: `test_huecos_mdn.py` (estática) y `test_huecos_mdn_navegador.py` (Chromium; MDN simulado). Una página nueva debe decidirse en `CON_ANUNCIO` o `SIN_ANUNCIO`.
- **Textos pendientes de Eusebio**: privacidad y seguridad llevan una marca `PENDIENTE-EUSEBIO` para lo que cuenta que Metafy recibe la visita (IP y navegador).
