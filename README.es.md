**Español** · [English](README.md)

![Tableros de Pinterest, sin token](assets/banner.png)

# pinterest-board-rss

Trae los pines más recientes de cualquier tablero público de Pinterest, sin token de la API y sin iniciar sesión, y te los muestra todos en una sola imagen.

## Qué es esto

Un script pequeño de Python. Le das un tablero (como `alguien/su-tablero` o el link del tablero) y te lista el título, la descripción, el link y la imagen de cada pin. También puede bajar las imágenes y ponerlas en una cuadrícula numerada, una hoja de contactos, para que veas el tablero completo de un vistazo.

## El problema que resuelve

Quieres estudiar un tablero (tuyo, de un cliente, de la competencia) y la API oficial de Pinterest te pide una app de desarrollador y un token con el permiso `boards:read`. Los servicios de scraping como Firecrawl rechazan Pinterest. Todo tablero público ya tiene un feed RSS en `pinterest.com/<usuario>/<tablero>.rss`; este script lo lee por ti.

## Qué hay adentro

- `pinterest_board.py`: toda la herramienta.
- `tests/`: pruebas automáticas que corren sin internet contra un tablero de ejemplo inventado.

## Cómo instalarlo

1. Haz clic en el botón verde **Code** de esta página, luego en **Download ZIP**, y descomprímelo.
2. Abre la Terminal (Mac) o el Símbolo del sistema (Windows) en esa carpeta. Necesitas Python 3; las Mac ya lo traen. En Windows, escribe `py` donde esta página dice `python3`.
3. Solo si quieres la hoja de contactos, instala Pillow (una librería de imágenes): `python3 -m pip install --user Pillow`

**Sabrás que funcionó cuando** `python3 pinterest_board.py alguien/su-tablero` te muestre el nombre del tablero, cuántos pines encontró y una línea por pin.

## Cómo usarlo

```bash
python3 pinterest_board.py alguien/su-tablero                  # lista los pines
python3 pinterest_board.py https://www.pinterest.com/alguien/su-tablero/ --json
python3 pinterest_board.py alguien/su-tablero --download pines # guarda las imágenes (736 px)
python3 pinterest_board.py alguien/su-tablero --sheet tablero.png
```

La herramienta responde en inglés.

## Así se ve

![Una hoja de contactos con 12 pines de ejemplo en una cuadrícula numerada](assets/example.png)

*Hecha con cuadros de ejemplo inventados. Con un tablero real, cada número coincide con el número del pin en la lista.*

```mermaid
flowchart LR
  A[Link del tablero] --> B[Feed RSS] --> C[Lista de pines / JSON]
  B --> D[Imágenes a 736 px] --> E[Hoja de contactos PNG]
```

**Es seguro porque** solo lee páginas públicas de Pinterest, no necesita cuenta ni llave, y solo escribe los archivos que tú le pides (la carpeta de imágenes y el PNG). No envía tus datos a ningún lado.

<details>
<summary>Detalles técnicos</summary>

- **Stack:** Python 3.9+, solo la librería estándar (`urllib`, `xml.etree`). Pillow es opcional, para `--sheet`.
- **Cómo funciona:** convierte lo que le das en `usuario/tablero`, pide `https://www.pinterest.com/<usuario>/<tablero>.rss` (Pinterest redirige a un dominio del país; `urllib` sigue la redirección), lee cada `<item>`, saca la URL de la imagen del HTML de `<description>` y cambia `/236x/` por `/736x/` para tener la copia grande. Al bajar, prueba primero 736 px y, si falla, 236 px.
- **Limitaciones:** el feed solo trae los pines más recientes del tablero, unos 26. No hay paginación: `?page`, `?count`, `?limit`, `?page_size` y `?bookmark` devuelven la misma lista. Para el tablero completo necesitas la API oficial. Los tableros secretos no tienen feed público. Algunos pines vienen sin imagen, y el script te dice cuáles.
- **Pruebas:** `python3 -m unittest discover -s tests` (sin internet, con un feed de ejemplo).

</details>

## Preguntas y siguientes pasos

- Lo comparto tal cual: abre un issue y lo reviso cuando pueda.
- Licencia MIT.

## Más herramientas así

Publico herramientas gratis como esta en mi newsletter, [Val en Nerd Heart](https://valatnerdheart.substack.com).

## Quién lo hizo

Lo hice yo, [Valeria Alfuzzi](https://www.valeriaalfuzzi.com), consultora de Notion y arquitecta de sistemas con IA en [Nerd Heart](https://nerdheart.net). Si quieres algo así para tu negocio, o tienes una idea para mejorarlo, escríbeme a [team@nerdheart.net](mailto:team@nerdheart.net) o pasa por [valeriaalfuzzi.com](https://www.valeriaalfuzzi.com).
