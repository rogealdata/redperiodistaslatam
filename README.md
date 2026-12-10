# Sitio de la Red de Periodistas de Latinoamérica en París (RPLP)

Sitio estático. El contenido vive en `data/*.json`; el diseño, en `tools/build.py` (plantillas) y `public/css/styles.css`.

## Cómo se genera

```bash
python3 tools/build.py   # regenera public/*.html a partir de data/
```

La carpeta `public/` es lo que se publica en GitHub Pages. Se puede probar en local con
`cd public && python3 -m http.server`.

## Contenido (`data/`)

| Archivo | Qué contiene |
|---|---|
| `site.json` | Textos generales (misión, visión, objetivos, requisitos, beneficios), contacto y redes |
| `convocatorias.json` | Convocatorias. Solo se muestran las de `acceso: "Pública"` y `publicar: true` |
| `directorio.json` | Perfiles. Solo se muestran los de `autoriza_publicar: true` |
| `boletines.json` | Archivo de boletines. Solo se muestran los de `publicar: true` |

Las fechas límite van como `AAAA-MM-DD` o `null`. El contenido de ejemplo está entre [corchetes].

## Formularios

Sin servicio configurado, el envío abre el correo del usuario con el mensaje ya redactado.
Para usar un servicio (Formspree, Tally, etc.) escribe su dirección en `form_endpoint`
(Únete) dentro de `data/site.json`. El enlace al Substack está en `substack` (mismo archivo).

## Notion como fuente del contenido

La página de Notion «Contenido del sitio · RPLP» tiene cuatro tablas (Convocatorias, Directorio, Boletines, Textos).
`tools/notion_sync.py` las lee por la API de Notion y actualiza `data/*.json`; después `tools/build.py` regenera `public/`.

- **No edites a mano los JSON de `data/`**: la próxima sincronización los sobrescribe. Cambia el contenido en Notion.
- Solo llega al repositorio lo publicable: «Publicar» marcado (en el Directorio, «Autoriza publicar») y, en
  Convocatorias, `Acceso = Pública`. **Este repositorio puede ser público: nada privado debe pasar por Notion hacia aquí.**
- Los ids de las tablas están en `data/notion_ids.json` (no son secretos). El token **nunca** va en el repositorio: es el
  secreto de GitHub `NOTION_TOKEN`. Sin él, la sincronización no hace nada.
- Pruebas (no necesitan token ni red): `python3 -m unittest tools/test_notion_sync.py -v`

## Publicación en GitHub Pages

El flujo `.github/workflows/sync-y-publica.yml` sincroniza cada 30 minutos (o a mano), reconstruye el sitio y, solo si
cambió `data/` (o si alguien sube cambios a `main`, o se lanza a mano), lo publica en GitHub Pages.
El dominio `redperiodistaslatam.com` sigue registrado en SiteGround; solo se añaden registros en su zona DNS
(cuatro `A`, cuatro `AAAA` para la raíz y un `CNAME` para `www`). El dominio se configura en
Settings → Pages del repositorio (con publicación por flujo de Actions no hace falta un archivo `CNAME`).

Secreto de GitHub necesario: `NOTION_TOKEN`.
