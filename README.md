# Sitio de la Red de Periodistas de Latinoamérica en París (RPLP)

Sitio estático. El contenido vive en `data/*.json`; el diseño, en `tools/build.py` (plantillas) y `public/css/styles.css`.

## Cómo se genera

```bash
python3 tools/build.py   # regenera public/*.html a partir de data/
```

La carpeta `public/` es lo que se publica en SiteGround. Se puede probar en local con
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
(Únete) y `newsletter_endpoint` (boletín) dentro de `data/site.json`.

## Pendiente

- Sincronización desde Notion (`tools/notion_sync.py`): cuando exista, los JSON de `data/` serán generados y no se editarán a mano.
- Despliegue a SiteGround con GitHub Actions.
