#!/usr/bin/env python3
"""Sincroniza el contenido del sitio desde Notion hacia data/*.json.

Solo biblioteca estándar. API REST de Notion (Notion-Version 2022-06-28).
Variable de entorno requerida: NOTION_TOKEN. Si falta, no hace nada y termina sin error.

Reglas:
- Solo se escriben filas publicables: «Publicar» marcado (en el Directorio, «Autoriza publicar»)
  y, en Convocatorias, Acceso = Pública. Lo demás nunca llega al repositorio.
- Notion no garantiza el orden de las filas: cada tabla se ordena siempre igual.
- Si una tabla llega vacía o hay un dato inválido, falla con un mensaje claro y no escribe nada.
"""
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = pathlib.Path(os.environ.get("RPLP_DATA", ROOT / "data"))
API = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"

TIPOS = ["Beca", "Formación", "Residencia", "Convocatoria", "Recursos"]
ACCESOS = ["Pública", "Miembros"]
BLOQUES = ["Portada", "Misión y visión", "Objetivo", "Valor", "Requisito", "Beneficio",
           "Qué pedimos", "Boletín", "Recurso", "Contacto"]


class SyncError(Exception):
    """Dato inválido o tabla vacía: se aborta sin escribir nada."""


# ---------- lectura de propiedades de Notion ----------
def rich_text(arr):
    """Texto plano con las cursivas marcadas como *texto* (el sitio las convierte en <em>)."""
    out = []
    for r in arr or []:
        t = r.get("plain_text", "")
        if r.get("annotations", {}).get("italic") and t.strip():
            lead = t[: len(t) - len(t.lstrip())]
            trail = t[len(t.rstrip()):]
            t = f"{lead}*{t.strip()}*{trail}"
        out.append(t)
    return "".join(out).strip()


def prop(row, name):
    p = row.get("properties", {}).get(name)
    if p is None:
        raise SyncError(f"Falta la columna «{name}» en la tabla. No cambies los nombres de las columnas.")
    return p


def p_title(row, name):
    return rich_text(prop(row, name).get("title"))


def p_text(row, name):
    return rich_text(prop(row, name).get("rich_text"))


def p_select(row, name, allowed, titulo):
    s = prop(row, name).get("select")
    if not s:
        raise SyncError(f"«{titulo}»: la columna «{name}» está vacía.")
    if s["name"] not in allowed:
        raise SyncError(f"«{titulo}»: «{s['name']}» no es una opción válida de «{name}» ({', '.join(allowed)}).")
    return s["name"]


def p_url(row, name):
    return (prop(row, name).get("url") or "").strip()


def p_check(row, name):
    return bool(prop(row, name).get("checkbox"))


def p_number(row, name):
    n = prop(row, name).get("number")
    return float(n) if n is not None else 0.0


def p_date(row, name, titulo):
    d = prop(row, name).get("date")
    if not d or not d.get("start"):
        return None
    inicio = d["start"][:10]
    partes = inicio.split("-")
    ok = len(partes) == 3 and all(x.isdigit() for x in partes) and len(partes[0]) == 4
    if ok:
        y, m, dd = (int(x) for x in partes)
        ok = 1 <= m <= 12 and 1 <= dd <= 31
    if not ok:
        raise SyncError(f"«{titulo}»: la fecha «{d['start']}» no es válida.")
    return inicio


def created(row):
    return row.get("created_time", "")


# ---------- transformaciones (filas de Notion -> JSON del sitio) ----------
def convocatorias(rows):
    out = []
    for r in rows:
        titulo = p_title(r, "Título")
        if not titulo:
            raise SyncError("Hay una fila de Convocatorias sin título.")
        fila = {
            "titulo": titulo,
            "tipo": p_select(r, "Tipo", TIPOS, titulo),
            "fecha_limite": p_date(r, "Fecha límite", titulo),
            "organizacion": p_text(r, "Organización"),
            "enlace": p_url(r, "Enlace"),
            "acceso": p_select(r, "Acceso", ACCESOS, titulo),
            "publicar": p_check(r, "Publicar"),
        }
        if fila["publicar"] and fila["acceso"] == "Pública":
            out.append((fila, created(r)))
    out.sort(key=lambda t: (t[0]["fecha_limite"] or "9999-99-99", t[0]["tipo"], t[0]["titulo"], t[1]))
    return [f for f, _ in out]


def directorio(rows):
    out = []
    for r in rows:
        nombre = p_title(r, "Nombre")
        if not nombre:
            raise SyncError("Hay una fila del Directorio sin nombre.")
        fila = {
            "nombre": nombre,
            "especialidades": p_text(r, "Especialidades"),
            "idiomas": p_text(r, "Idiomas"),
            "pais": p_text(r, "País de origen"),
            "enlace": p_text(r, "Enlace"),
            "autoriza_publicar": p_check(r, "Autoriza publicar"),
        }
        if fila["autoriza_publicar"]:
            out.append((fila, created(r)))
    out.sort(key=lambda t: (t[0]["nombre"], t[0]["especialidades"], t[0]["idiomas"], t[0]["pais"], t[0]["enlace"], t[1]))
    return [f for f, _ in out]


def boletines(rows):
    out = []
    for r in rows:
        mes = p_title(r, "Mes")
        fila = {"mes": mes, "resumen": p_text(r, "Resumen"), "enlace": p_url(r, "Enlace"),
                "publicar": p_check(r, "Publicar")}
        if not mes:
            raise SyncError("Hay una fila de Boletines sin mes.")
        if fila["publicar"]:
            out.append((fila, created(r)))
    # Más reciente primero; el desempate por creación y luego por texto mantiene el orden estable.
    out.sort(key=lambda t: (t[1], t[0]["mes"], t[0]["resumen"]), reverse=True)
    return [f for f, _ in out]


def textos(rows, site):
    """Actualiza solo las claves que vienen de Notion; el resto de site.json se conserva."""
    grupos = {b: [] for b in BLOQUES}
    for r in rows:
        titulo = p_title(r, "Título")
        if not titulo:
            raise SyncError("Hay una fila de Textos sin título.")
        if not p_check(r, "Publicar"):
            continue
        b = p_select(r, "Bloque", BLOQUES, titulo)
        grupos[b].append({"titulo": titulo, "texto": p_text(r, "Texto"), "enlace": p_url(r, "Enlace"),
                          "orden": p_number(r, "Orden"), "creada": created(r)})
    for lst in grupos.values():
        lst.sort(key=lambda f: (f["orden"], f["titulo"], f["creada"]))

    def unico(bloque, titulo, campo="texto"):
        for f in grupos[bloque]:
            if f["titulo"] == titulo:
                if not f[campo]:
                    raise SyncError(f"Textos: «{titulo}» ({bloque}) no tiene {campo}.")
                return f[campo]
        raise SyncError(f"Textos: falta la fila «{titulo}» del bloque «{bloque}» (con Publicar marcado).")

    def lista(bloque):
        if not grupos[bloque]:
            raise SyncError(f"Textos: el bloque «{bloque}» no tiene filas publicadas.")
        return grupos[bloque]

    s = dict(site)
    s["lema"] = unico("Portada", "Lema de la portada")
    s["bajada"] = unico("Portada", "Bajada de la portada")
    s["mision"] = unico("Misión y visión", "Misión")
    s["vision"] = unico("Misión y visión", "Visión")
    s["fundacion"] = unico("Misión y visión", "Fundación")
    s["objetivos"] = [f["texto"] for f in lista("Objetivo")]
    s["valores"] = [f["titulo"] for f in lista("Valor")]
    s["requisitos"] = [f["texto"] for f in lista("Requisito")]
    s["beneficios"] = [{"titulo": f["titulo"], "texto": f["texto"]} for f in lista("Beneficio")]
    s["que_pedimos"] = unico("Qué pedimos", "Qué pedimos")
    s["boletin_partes"] = [{"titulo": f["titulo"], "texto": f["texto"]} for f in lista("Boletín")]
    s["recursos"] = [{"titulo": f["titulo"], "enlace": f["enlace"]} for f in grupos["Recurso"]]
    s["correo"] = unico("Contacto", "Correo")
    s["instagram"] = unico("Contacto", "Instagram", "enlace")
    s["facebook"] = unico("Contacto", "Facebook", "enlace")
    return s


def build_all(tablas, site_actual):
    """tablas: {"convocatorias": [filas], ...} tal como las devuelve la API. Devuelve los JSON nuevos."""
    nombres = {"convocatorias": "Convocatorias", "directorio": "Directorio", "boletines": "Boletines", "textos": "Textos"}
    for k, label in nombres.items():
        if not tablas.get(k):
            raise SyncError(f"La tabla «{label}» llegó vacía. Se cancela la sincronización para no borrar el sitio.")
    return {
        "convocatorias.json": convocatorias(tablas["convocatorias"]),
        "directorio.json": directorio(tablas["directorio"]),
        "boletines.json": boletines(tablas["boletines"]),
        "site.json": textos(tablas["textos"], site_actual),
    }


# ---------- E/S ----------
def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def write_if_changed(nuevos, data_dir=None):
    data_dir = pathlib.Path(data_dir or DATA)
    cambiados = []
    for nombre, obj in nuevos.items():
        ruta = data_dir / nombre
        texto = dump(obj)
        if not ruta.exists() or ruta.read_text(encoding="utf-8") != texto:
            ruta.write_text(texto, encoding="utf-8")
            cambiados.append(nombre)
    return cambiados


def query_all(db_id, token):
    rows, cursor = [], None
    while True:
        body = {"page_size": 100}
        if cursor:
            body["start_cursor"] = cursor
        req = urllib.request.Request(
            f"{API}/databases/{db_id}/query", data=json.dumps(body).encode(), method="POST",
            headers={"Authorization": f"Bearer {token}", "Notion-Version": NOTION_VERSION,
                     "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.load(resp)
        except urllib.error.HTTPError as err:
            detalle = err.read().decode("utf-8", "replace")[:300]
            if err.code in (401, 403):
                raise SyncError("Notion rechazó el acceso. Revisa que el token sea válido y que la integración esté "
                                "conectada a la página «Contenido del sitio · RPLP».") from err
            if err.code == 404:
                raise SyncError(f"Notion no encontró la tabla {db_id}. ¿La integración está conectada a la página?") from err
            raise SyncError(f"Error de Notion ({err.code}): {detalle}") from err
        except urllib.error.URLError as err:
            raise SyncError(f"No se pudo conectar con Notion: {err.reason}") from err
        rows.extend(data.get("results", []))
        if not data.get("has_more"):
            return rows
        cursor = data.get("next_cursor")


def main():
    token = os.environ.get("NOTION_TOKEN", "").strip()
    if not token:
        print("NOTION_TOKEN no está definido: no se sincroniza nada.")
        return 0
    ids = json.loads((DATA / "notion_ids.json").read_text(encoding="utf-8"))
    try:
        tablas = {k: query_all(v, token) for k, v in ids.items()}
        site = json.loads((DATA / "site.json").read_text(encoding="utf-8"))
        nuevos = build_all(tablas, site)
    except SyncError as err:
        print(f"ERROR: {err}", file=sys.stderr)
        return 1
    cambiados = write_if_changed(nuevos)
    print("Sin cambios." if not cambiados else "Actualizado: " + ", ".join(cambiados))
    return 0


if __name__ == "__main__":
    sys.exit(main())
