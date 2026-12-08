#!/usr/bin/env python3
"""Pruebas de la sincronización con Notion. No necesitan token ni red.

Genera filas con la forma de la API de Notion a partir de los JSON actuales, corre la
sincronización y comprueba que sale lo mismo (y que el sitio regenerado es idéntico).

    python3 -m unittest tools/test_notion_sync.py -v      (desde la raíz del repositorio)
"""
import copy
import filecmp
import json
import os
import pathlib
import random
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import notion_sync as ns  # noqa: E402


# ---------- generador de filas con la forma de la API ----------
def rt(texto, italic=False):
    return [{"plain_text": texto, "annotations": {"italic": italic}}] if texto else []


def title(t):
    return {"type": "title", "title": rt(t)}


def text(t):
    return {"type": "rich_text", "rich_text": rt(t)}


def select(n):
    return {"type": "select", "select": {"name": n} if n else None}


def url(u):
    return {"type": "url", "url": u or None}


def check(b):
    return {"type": "checkbox", "checkbox": b}


def number(n):
    return {"type": "number", "number": n}


def date(d):
    return {"type": "date", "date": {"start": d} if d else None}


def row(i, props):
    # created_time decrece con i: la fila 0 es la más reciente
    return {"id": f"fila-{i}", "created_time": f"2026-12-{28 - min(i, 27):02d}T10:00:00.000Z", "properties": props}


def rows_convocatorias(data):
    return [row(i, {"Título": title(c["titulo"]), "Tipo": select(c["tipo"]), "Fecha límite": date(c["fecha_limite"]),
                    "Organización": text(c["organizacion"]), "Enlace": url(c["enlace"]),
                    "Acceso": select(c["acceso"]), "Publicar": check(c["publicar"])}) for i, c in enumerate(data)]


def rows_directorio(data):
    return [row(i, {"Nombre": title(p["nombre"]), "Especialidades": text(p["especialidades"]),
                    "Idiomas": text(p["idiomas"]), "País de origen": text(p["pais"]), "Enlace": text(p["enlace"]),
                    "Autoriza publicar": check(p["autoriza_publicar"])}) for i, p in enumerate(data)]


def rows_boletines(data):
    return [row(i, {"Mes": title(b["mes"]), "Resumen": text(b["resumen"]), "Enlace": url(b["enlace"]),
                    "Publicar": check(b["publicar"])}) for i, b in enumerate(data)]


def rows_textos(s):
    rows = []

    def add(titulo, bloque, texto="", enlace="", orden=1):
        rows.append(row(len(rows), {"Título": title(titulo), "Bloque": select(bloque), "Texto": text(texto),
                                    "Enlace": url(enlace), "Orden": number(orden), "Publicar": check(True)}))
    add("Lema de la portada", "Portada", s["lema"], orden=1)
    add("Bajada de la portada", "Portada", s["bajada"], orden=2)
    add("Misión", "Misión y visión", s["mision"], orden=1)
    add("Visión", "Misión y visión", s["vision"], orden=2)
    add("Fundación", "Misión y visión", s["fundacion"], orden=3)
    for k, t in enumerate(s["objetivos"]):
        add(f"Objetivo {k + 1}", "Objetivo", t, orden=k + 1)
    for k, t in enumerate(s["valores"]):
        add(t, "Valor", orden=k + 1)
    for k, t in enumerate(s["requisitos"]):
        add(f"Requisito {k + 1}", "Requisito", t, orden=k + 1)
    for k, b in enumerate(s["beneficios"]):
        add(b["titulo"], "Beneficio", b["texto"], orden=k + 1)
    add("Qué pedimos", "Qué pedimos", s["que_pedimos"])
    for k, b in enumerate(s["boletin_partes"]):
        add(b["titulo"], "Boletín", b["texto"], orden=k + 1)
    for k, r in enumerate(s["recursos"]):
        add(r["titulo"], "Recurso", enlace=r["enlace"], orden=k + 1)
    add("Correo", "Contacto", s["correo"], orden=1)
    add("Instagram", "Contacto", enlace=s["instagram"], orden=2)
    add("Facebook", "Contacto", enlace=s["facebook"], orden=3)
    return rows


def all_tables(site, conv, dire, bol):
    return {"convocatorias": rows_convocatorias(conv), "directorio": rows_directorio(dire),
            "boletines": rows_boletines(bol), "textos": rows_textos(site)}


def load_data(directory):
    d = pathlib.Path(directory)
    return {n: json.loads((d / f"{n}.json").read_text(encoding="utf-8"))
            for n in ("site", "convocatorias", "directorio", "boletines")}


class Base(unittest.TestCase):
    def setUp(self):
        self.d = load_data(ROOT / "data")
        self.tablas = all_tables(self.d["site"], self.d["convocatorias"], self.d["directorio"], self.d["boletines"])

    def sync(self, tablas=None):
        return ns.build_all(tablas or self.tablas, self.d["site"])


class IdaYVuelta(Base):
    def test_los_json_actuales_salen_iguales(self):
        nuevo = self.sync()
        self.assertEqual(nuevo["convocatorias.json"], self.d["convocatorias"])
        self.assertEqual(nuevo["directorio.json"], self.d["directorio"])
        self.assertEqual(nuevo["boletines.json"], self.d["boletines"])
        self.assertEqual(nuevo["site.json"], self.d["site"])

    def test_el_sitio_regenerado_es_identico(self):
        nuevo = self.sync()
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            (tmp / "data").mkdir()
            ns.write_if_changed(nuevo, tmp / "data")
            (tmp / "data" / "notion_ids.json").write_text((ROOT / "data" / "notion_ids.json").read_text())
            for pub, datos in (("a", ROOT / "data"), ("b", tmp / "data")):
                env = dict(os.environ, RPLP_DATA=str(datos), RPLP_OUT=str(tmp / pub))
                (tmp / pub).mkdir()
                subprocess.run([sys.executable, str(HERE / "build.py")], check=True, env=env, capture_output=True)
            cmp = filecmp.dircmp(tmp / "a", tmp / "b")
            self.assertEqual(cmp.diff_files, [])
            self.assertEqual(cmp.left_only + cmp.right_only, [])

    def test_sin_cambios_no_reescribe_archivos(self):
        with tempfile.TemporaryDirectory() as tmp:
            primero = ns.write_if_changed(self.sync(), tmp)
            self.assertTrue(primero)
            self.assertEqual(ns.write_if_changed(self.sync(), tmp), [])


class Orden(Base):
    def test_el_orden_de_notion_no_importa(self):
        esperado = self.sync()
        for semilla in range(5):
            baraja = copy.deepcopy(self.tablas)
            for k in baraja:
                random.Random(semilla).shuffle(baraja[k])
            self.assertEqual(self.sync(baraja), esperado)


class Publicacion(Base):
    def test_solo_sale_lo_publicable(self):
        self.tablas["convocatorias"].append(row(90, {
            "Título": title("Solo miembros"), "Tipo": select("Beca"), "Fecha límite": date(None),
            "Organización": text("X"), "Enlace": url(""), "Acceso": select("Miembros"), "Publicar": check(True)}))
        self.tablas["convocatorias"].append(row(91, {
            "Título": title("Sin publicar"), "Tipo": select("Beca"), "Fecha límite": date(None),
            "Organización": text("X"), "Enlace": url(""), "Acceso": select("Pública"), "Publicar": check(False)}))
        self.tablas["directorio"].append(row(92, {
            "Nombre": title("Sin permiso"), "Especialidades": text(""), "Idiomas": text(""),
            "País de origen": text(""), "Enlace": text(""), "Autoriza publicar": check(False)}))
        titulos = [c["titulo"] for c in self.sync()["convocatorias.json"]]
        self.assertNotIn("Solo miembros", titulos)
        self.assertNotIn("Sin publicar", titulos)
        self.assertNotIn("Sin permiso", [p["nombre"] for p in self.sync()["directorio.json"]])


class Cursivas(Base):
    def test_cursivas_a_marcas(self):
        self.assertEqual(ns.rich_text([{"plain_text": "Ver ", "annotations": {"italic": False}},
                                        {"plain_text": "Le Monde ", "annotations": {"italic": True}},
                                        {"plain_text": "hoy", "annotations": {"italic": False}}]), "Ver *Le Monde* hoy")

    def test_el_sitio_las_convierte_en_em_y_escapa_el_resto(self):
        sys.path.insert(0, str(HERE))
        import build
        self.assertEqual(build.x("Ver *Le Monde* <b>hoy</b>"), "Ver <em>Le Monde</em> &lt;b&gt;hoy&lt;/b&gt;")


class Errores(Base):
    def test_tabla_vacia_falla_con_mensaje_claro(self):
        for k in self.tablas:
            t = copy.deepcopy(self.tablas)
            t[k] = []
            with self.assertRaises(ns.SyncError) as cm:
                self.sync(t)
            self.assertIn("llegó vacía", str(cm.exception))

    def test_tipo_invalido(self):
        t = copy.deepcopy(self.tablas)
        t["convocatorias"][0]["properties"]["Tipo"] = select("Inventado")
        with self.assertRaisesRegex(ns.SyncError, "no es una opción válida"):
            self.sync(t)

    def test_fecha_invalida(self):
        t = copy.deepcopy(self.tablas)
        t["convocatorias"][0]["properties"]["Fecha límite"] = date("mañana")
        with self.assertRaisesRegex(ns.SyncError, "no es válida"):
            self.sync(t)

    def test_falta_una_columna(self):
        t = copy.deepcopy(self.tablas)
        del t["directorio"][0]["properties"]["Idiomas"]
        with self.assertRaisesRegex(ns.SyncError, "Falta la columna"):
            self.sync(t)

    def test_falta_un_texto_obligatorio(self):
        t = copy.deepcopy(self.tablas)
        t["textos"] = [r for r in t["textos"] if ns.p_title(r, "Título") != "Misión"]
        with self.assertRaisesRegex(ns.SyncError, "falta la fila"):
            self.sync(t)

    def test_un_error_no_escribe_nada(self):
        t = copy.deepcopy(self.tablas)
        t["convocatorias"][0]["properties"]["Tipo"] = select("Inventado")
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ns.SyncError):
                nuevos = self.sync(t)
                ns.write_if_changed(nuevos, tmp)
            self.assertEqual(list(pathlib.Path(tmp).iterdir()), [])

    def test_sin_token_no_hace_nada(self):
        env = {k: v for k, v in os.environ.items() if k != "NOTION_TOKEN"}
        r = subprocess.run([sys.executable, str(HERE / "notion_sync.py")], env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("no se sincroniza nada", r.stdout)


if __name__ == "__main__":
    unittest.main()
