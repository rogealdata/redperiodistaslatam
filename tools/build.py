#!/usr/bin/env python3
"""Genera las páginas HTML de public/ a partir de data/*.json.

Solo biblioteca estándar. Uso:  python3 tools/build.py
El diseño vive aquí (plantillas) y en public/css/styles.css; el contenido, en data/.
"""
import json
import os
import pathlib
import re
from html import escape as e

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = pathlib.Path(os.environ.get("RPLP_DATA", ROOT / "data"))
OUT = pathlib.Path(os.environ.get("RPLP_OUT", ROOT / "public"))

TIPOS = {  # color de cada tipo de convocatoria
    "Beca": "var(--red)", "Formación": "var(--blue)", "Residencia": "var(--green)",
    "Convocatoria": "var(--yellow)", "Recursos": "var(--blue)",
}
COLORES = ["c0", "c1", "c2", "c3"]


def x(s):
    """Escapa el texto y convierte *cursivas* (de Notion) en <em> seguro."""
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", e(str(s)))


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


SITE = load("site.json")
CONV = load("convocatorias.json")
DIR = load("directorio.json")
BOL = load("boletines.json")


# ---------- utilidades ----------
def iniciales(nombre):
    limpio = nombre.replace("[", "").replace("]", "")
    partes = [p for p in limpio.split() if p]
    return "".join(p[0] for p in partes[:2]).upper() or "RP"


def fecha_txt(f):
    if not f:
        return "[fecha por confirmar]"
    y, m, d = f.split("-")
    meses = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
             "septiembre", "octubre", "noviembre", "diciembre"]
    return f"{int(d)} de {meses[int(m) - 1]} de {y}"


def clave_orden(c):
    return (c.get("fecha_limite") or "9999-99-99", c["tipo"], c["titulo"])


def convocatorias_publicas():
    filas = [c for c in CONV if c.get("publicar") and c.get("acceso") == "Pública"]
    return sorted(filas, key=clave_orden)


def directorio_publico():
    filas = [p for p in DIR if p.get("autoriza_publicar")]
    return sorted(filas, key=lambda p: (p["nombre"], p["especialidades"]))


def boletines_publicos():
    return [b for b in BOL if b.get("publicar")]


def enlace(texto, url, cls="link"):
    if url and url.startswith("http"):
        return f'<a class="{cls}" href="{e(url)}" rel="noopener">{x(texto)}</a>'
    return f"<span>{x(texto)}</span>"


# ---------- piezas comunes ----------
ICON_IG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="5"/><circle cx="12" cy="12" r="3.6"/><circle cx="17" cy="7" r="1.2" fill="currentColor" stroke="none"/></svg>'
ICON_FB = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M13.5 21v-7.5h2.6l.5-3.2h-3.1V8.4c0-.9.4-1.6 1.7-1.6h1.5V4.1c-.3 0-1.3-.1-2.3-.1-2.4 0-4 1.5-4 4.1v2.2H7.8v3.2h2.6V21h3.1z"/></svg>'
ICON_MAIL = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M3 6.5A1.5 1.5 0 0 1 4.5 5h15A1.5 1.5 0 0 1 21 6.5v.4l-9 5.6-9-5.6v-.4z"/><path d="M3 9.2v8.3A1.5 1.5 0 0 0 4.5 19h15a1.5 1.5 0 0 0 1.5-1.5V9.2l-9 5.6-9-5.6z"/></svg>'
ICON_MOON = '<svg class="moon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4 8 8 0 1 0 20 14.5z"/></svg>'
ICON_SUN = '<svg class="sun" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.5" stroke="none"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M4.9 19.1L7 17M17 7l2.1-2.1" fill="none"/></svg>'

NAV = [("quienes", "quienes-somos.html", "Quiénes somos"), ("directorio", "directorio.html", "Directorio"),
       ("oportunidades", "oportunidades.html", "Oportunidades"), ("newsletter", "newsletter.html", "Newsletter")]


def header(current):
    cur = ' aria-current="page"'
    nav = "".join(
        f'<a href="{href}"{cur if key == current else ""}>{label}</a>' for key, href, label in NAV)
    return f'''<header class="site-header">
<div class="wrap top-row">
<a class="icon-btn" href="{e(SITE['instagram'])}" aria-label="Instagram" rel="noopener">{ICON_IG}</a>
<a class="icon-btn" href="{e(SITE['facebook'])}" aria-label="Facebook" rel="noopener">{ICON_FB}</a>
<a class="icon-btn" href="mailto:{e(SITE['correo'])}" aria-label="Correo electrónico">{ICON_MAIL}</a>
<button type="button" class="icon-btn theme-btn" data-theme-toggle aria-label="Cambiar a modo oscuro">{ICON_MOON}{ICON_SUN}</button>
</div>
<div class="wrap nav-row">
<nav class="nav" aria-label="Principal">{nav}</nav>
<a class="brand" href="index.html" aria-label="{e(SITE['nombre'])}, inicio">
<img class="logo-light" src="img/logo-horizontal-claro.png" width="600" height="209" alt="Logotipo RPLP: {e(SITE['nombre'])}">
<img class="logo-dark" src="img/logo-horizontal-oscuro.png" width="600" height="235" alt="Logotipo RPLP: {e(SITE['nombre'])}">
</a>
<div class="cta-slot"><a class="btn btn-yellow" href="unete.html">Únete</a></div>
</div>
</header>'''


def footer():
    secciones = "".join(f'<a href="{h}">{l}</a>' for _, h, l in NAV) + '<a href="unete.html" style="color:var(--yellow);font-weight:700">Únete</a>'
    return f'''<footer class="site-footer">
<div class="wrap foot">
<div class="foot-top">
<div class="foot-brand">
<img src="img/logo-horizontal-oscuro.png" width="600" height="235" alt="Logotipo RPLP sobre fondo oscuro">
<p>Contamos historias desde lejos.</p>
</div>
<div class="foot-cols">
<div class="foot-col"><h2>SECCIONES</h2>{secciones}</div>
<div class="foot-col"><h2>CONTACTO</h2><a href="mailto:{e(SITE['correo'])}">{e(SITE['correo'])}</a><p class="soft">París, Francia</p></div>
</div>
</div>
<div class="foot-bottom"><p>© 2026 {e(SITE['nombre'])} ({e(SITE['siglas'])})</p><p>Esta web usa fotografía propia o con crédito y permiso.</p></div>
</div>
</footer>'''


def page(filename, title, current, body, desc):
    full_title = f"{title} · RPLP" if filename != "index.html" else f"{SITE['siglas']} · {SITE['nombre']}"
    html = f'''<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(full_title)}</title>
<meta name="description" content="{e(desc.replace('*', ''))}">
<meta name="theme-color" content="#312D44">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="css/styles.css">
<script>try{{var t=localStorage.getItem('rplp-theme');if(t)document.documentElement.setAttribute('data-theme',t)}}catch(e){{}}</script>
</head>
<body>
<a class="skip" href="#main">Saltar al contenido</a>
{header(current)}
<main id="main">
{body}
</main>
{footer()}
<script src="js/site.js" defer></script>
</body>
</html>
'''
    (OUT / filename).write_text(html, encoding="utf-8")


# ---------- páginas ----------
def p_index():
    ops = convocatorias_publicas()[:3]
    mini = "".join(f'''<div class="op-mini"><div class="tagline"><span class="dot" style="background:{TIPOS.get(o['tipo'], 'var(--fg)')}"></span><p class="tag">{e(o['tipo'])}</p></div>
<a href="oportunidades.html">{x(o['titulo'])}</a><p class="date">Cierra el {e(fecha_txt(o.get('fecha_limite')))}</p></div>''' for o in ops)
    cols = ["var(--red)", "var(--blue)", "var(--green)"]
    cards = "".join(f'''<article class="card3"><div class="ph" role="img" aria-label="Espacio para ilustración o fotografía del boletín"><svg viewBox="0 0 320 200" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><circle cx="{160 + 30 * (k - 1)}" cy="100" r="46" fill="{cols[k]}"/></svg><span>Imagen · [crédito]</span></div>
<p class="kicker">Boletín mensual · [mes]</p><h3><a href="newsletter.html">{x(pt['titulo'])}</a></h3><p>{x(pt['texto'])}</p></article>''' for k, pt in enumerate(SITE["boletin_partes"]))
    gente = directorio_publico()[:6]
    avatars = "".join(f'''<div><p class="avatar {COLORES[k % 4]}" aria-hidden="true">{e(iniciales(p['nombre']))}</p><p class="pm-name">{x(p['nombre'])}</p><p class="pm-sub">{x(p['especialidades'])}</p></div>''' for k, p in enumerate(gente))
    body = f'''<section class="night"><div class="wrap hero">
<div class="hero-copy"><h1>{x(SITE['lema'])}</h1><p class="lead">{x(SITE['bajada'])}</p>
<div class="btns"><a class="btn btn-yellow btn-lg" href="unete.html">Únete a la red</a><a class="btn btn-light btn-lg" href="oportunidades.html">Ver oportunidades</a></div></div>
<svg width="420" height="360" viewBox="0 0 420 360" role="img" aria-label="Cuatro personas representadas por nodos de colores, conectadas por líneas"><line x1="60" y1="270" x2="150" y2="70" stroke="#8E8A9F" stroke-width="4"/><line x1="150" y1="70" x2="270" y2="230" stroke="#8E8A9F" stroke-width="4"/><line x1="270" y1="230" x2="360" y2="90" stroke="#8E8A9F" stroke-width="4"/><line x1="60" y1="270" x2="270" y2="230" stroke="#8E8A9F" stroke-width="4"/><circle cx="60" cy="270" r="38" fill="#EC5B60"/><circle cx="150" cy="70" r="38" fill="#F7CA5A"/><circle cx="270" cy="230" r="38" fill="#3A5AF6"/><circle cx="360" cy="90" r="38" fill="#49A22E"/></svg>
</div></section>
<div class="wrap home-grid">
<article class="feature"><div class="ph" role="img" aria-label="Espacio para la fotografía de la portada del boletín"><svg viewBox="0 0 640 400" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><line x1="110" y1="290" x2="250" y2="120" stroke="#8E8A9F" stroke-width="3"/><line x1="250" y1="120" x2="420" y2="250" stroke="#8E8A9F" stroke-width="3"/><line x1="420" y1="250" x2="540" y2="110" stroke="#8E8A9F" stroke-width="3"/><circle cx="110" cy="290" r="26" fill="#EC5B60"/><circle cx="250" cy="120" r="26" fill="#F7CA5A"/><circle cx="420" cy="250" r="26" fill="#3A5AF6"/><circle cx="540" cy="110" r="26" fill="#49A22E"/></svg><span>Fotografía · [crédito de la autoría]</span></div>
<p class="eyebrow">Newsletter · [mes y año]</p>
<h2><a href="newsletter.html">El boletín del mes: oportunidades, reuniones y cultura de la red</a></h2>
<p>Cada mes reunimos en un solo correo lo que necesitas saber para trabajar y vivir el periodismo desde París.</p>
<a class="link" href="newsletter.html">Leer el boletín</a></article>
<aside class="side"><div class="box"><div class="box-head"><p>OPORTUNIDADES</p><a href="oportunidades.html">Ver todas</a></div>{mini}</div>
<div class="night join"><p class="eyebrow">ÚNETE</p><p class="big">¿Eres periodista latinx en París? Este es tu espacio.</p><a class="btn btn-yellow" href="unete.html">Únete</a></div></aside>
</div>
<section class="wrap" style="padding-top:24px;padding-bottom:64px"><div class="sec-head"><h2>Newsletter</h2><a class="link" href="newsletter.html" style="text-decoration:none">Ver todos los boletines</a></div><div class="cards3">{cards}</div></section>
<section class="about"><div class="wrap about-in">
<div class="about-copy"><p class="eyebrow">Quiénes somos</p><h2>Una red para quienes cuentan Latinoamérica desde París</h2><p>{x(SITE['mision'])}</p><a class="btn btn-night" href="directorio.html">Conoce a quienes la integran</a></div>
<div class="people-mini"><div class="pm-grid">{avatars}</div><p class="muted" style="margin:24px 0 0;font-size:14px">Solo se publican los perfiles de quienes dan su autorización.</p></div>
</div></section>'''
    page("index.html", "Inicio", "inicio", body, SITE["bajada"])


def p_quienes():
    cols = ["c0", "c1", "c3", "c2"]
    objs = "".join(f'<div class="obj"><p class="num {cols[k % 4]}">{k + 1}</p><p>{x(t)}</p></div>' for k, t in enumerate(SITE["objetivos"]))
    valores = "".join(f'<p class="pill">{x(v)}</p>' for v in SITE["valores"])
    body = f'''<section class="night"><div class="wrap band qs-hero">
<div class="stack" style="gap:22px;flex:1 1 520px;min-width:0"><p class="eyebrow">Quiénes somos</p><h1>Contamos historias desde lejos</h1><p class="lead">{x(SITE['fundacion'])}</p></div>
<img class="logo-v" src="img/logo-vertical-claro.png" width="520" height="574" alt="Logotipo vertical de la RPLP sobre fondo claro">
</div></section>
<div class="wrap two"><div class="panel"><p class="eyebrow">Misión</p><p class="t">{x(SITE['mision'])}</p></div><div class="panel"><p class="eyebrow">Visión</p><p class="t">{x(SITE['vision'])}</p></div></div>
<section class="wrap" style="padding-top:56px"><div class="sec-head" style="margin-bottom:28px"><h2>Objetivos</h2></div><div class="objs">{objs}</div></section>
<section class="wrap" style="padding-top:56px"><p class="eyebrow" style="margin-bottom:16px">Valores <span class="tbc">[Por confirmar]</span></p><div class="pills">{valores}</div></section>
<section class="wrap" style="padding-top:56px;padding-bottom:80px"><div class="cta-band"><div style="flex:1 1 420px;min-width:0"><h3>Conoce a quienes integran la red</h3><p>El directorio reúne a periodistas de Latinoamérica en París, por especialidad, idioma y país de origen.</p></div><a class="btn btn-yellow" href="directorio.html">Ver el directorio</a></div></section>'''
    page("quienes-somos.html", "Quiénes somos", "quienes", body, SITE["fundacion"])


def p_directorio():
    gente = directorio_publico()
    cards = ""
    for k, p in enumerate(gente):
        link = enlace(p["enlace"], p.get("enlace_url", p["enlace"])) if p.get("enlace") else ""
        cards += f'''<article class="person" data-item><div class="photo {COLORES[k % 4]}" role="img" aria-label="Espacio para el retrato de {e(p['nombre'])}">{e(iniciales(p['nombre']))}</div>
<p class="nm">{x(p['nombre'])}</p><p class="sp">{x(p['especialidades'])}</p><p class="ln">{x(p['idiomas'])} · {x(p['pais'])}</p>{link}</article>'''
    body = f'''<section class="night"><div class="wrap band stack" style="gap:22px"><p class="eyebrow">Directorio</p><h1 style="max-width:940px">Periodistas de Latinoamérica en París</h1><p class="lead">Encuentra a una colega por especialidad, idioma o país de origen. Solo aparecen quienes dan su autorización.</p></div></section>
<section class="wrap" style="padding-top:40px;padding-bottom:40px">
<div class="sec-head"><h2>Nuestras periodistas</h2><p>{len(gente)} perfiles</p></div>
<div class="tools" style="margin-bottom:32px"><label class="vh" for="buscar">Buscar por nombre, especialidad, idioma o país</label><input id="buscar" type="search" placeholder="Buscar por nombre, especialidad, idioma o país" data-search="[data-item]"></div>
<div class="dir-grid">{cards}</div>
<p class="empty" data-empty hidden>No encontramos perfiles con esa búsqueda.</p>
</section>
<div class="wrap" style="padding-bottom:72px"><p class="notice">¿Formas parte de la red y quieres aparecer aquí? Escríbenos a <a class="link" href="mailto:{e(SITE['correo'])}">{e(SITE['correo'])}</a>. Tu perfil se publica solo con tu autorización.</p></div>'''
    page("directorio.html", "Directorio", "directorio", body, "Directorio de periodistas de Latinoamérica en París.")


def p_oportunidades():
    ops = convocatorias_publicas()
    tipos = []
    for o in ops:
        if o["tipo"] not in tipos:
            tipos.append(o["tipo"])
    chips = '<button type="button" class="chip" data-filter="*" aria-pressed="true">Todas</button>' + "".join(
        f'<button type="button" class="chip" data-filter="{e(t)}" aria-pressed="false">{e(t)}</button>' for t in tipos)
    filas = ""
    for o in ops:
        etiqueta = "ACTUALIZADA" if o["tipo"] == "Recursos" else "CIERRA"
        ver = enlace("Ver convocatoria", o.get("enlace", "")) if o.get("enlace") else ""
        filas += f'''<div class="op" data-item data-tipo="{e(o['tipo'])}"><div class="when"><p class="l">{etiqueta}</p><p class="d">{e(fecha_txt(o.get('fecha_limite')))}</p></div>
<div class="what"><div class="tagline"><span class="dot" style="background:{TIPOS.get(o['tipo'], 'var(--fg)')}"></span><p class="tag">{e(o['tipo'])}</p></div><span class="ti">{x(o['titulo'])}</span><p>{x(o['organizacion'])}</p>{ver}</div></div>'''
    recursos = "".join(
        (f'<a href="{e(r["enlace"])}" rel="noopener">{x(r["titulo"])}</a>' if r.get("enlace") else f'<p style="text-decoration:underline">{x(r["titulo"])}</p>') for r in SITE["recursos"])
    body = f'''<section class="night"><div class="wrap band stack" style="gap:22px"><p class="eyebrow">Oportunidades</p><h1 style="max-width:940px">Convocatorias, becas y recursos para hacer periodismo desde aquí</h1><p class="lead">Reunimos lo que encontramos para que no lo busques sola. Cada oportunidad lleva su fecha límite y un enlace claro.</p></div></section>
<div class="wrap" style="padding-top:36px"><div class="tools" data-filter-group="[data-item]"><p class="lbl">FILTRAR</p>{chips}</div></div>
<div class="wrap" style="padding-top:28px;padding-bottom:72px"><div class="ops-wrap">
<div class="ops-list">{filas}<p class="empty" data-empty hidden>No hay oportunidades de este tipo por ahora.</p></div>
<aside class="aside"><div class="card"><p class="eyebrow">Recursos para trabajar en Francia</p>{recursos}</div>
<div class="night members"><h3>Más oportunidades para miembros</h3><p>La lista mensual completa llega por correo a quienes forman parte de la red.</p><a class="btn btn-yellow" href="unete.html">Únete</a></div>
<div class="card"><p class="eyebrow">¿Conoces una oportunidad?</p><p>Escríbenos a <a href="mailto:{e(SITE['correo'])}">{e(SITE['correo'])}</a> y la compartimos con la red.</p></div></aside>
</div></div>'''
    page("oportunidades.html", "Oportunidades", "oportunidades", body, "Convocatorias, becas y recursos para periodistas de Latinoamérica en París.")


def p_newsletter():
    cols = ["var(--red)", "var(--blue)", "var(--green)"]
    partes = "".join(f'''<section class="part"><div class="k"><span class="dot" style="width:14px;height:14px;background:{cols[k % 3]}"></span><p>PARTE {k + 1}</p></div><h3>{x(pt['titulo'])}</h3><p>{x(pt['texto'])}</p><p class="pt">[Primer punto del boletín]</p><p class="pt">[Segundo punto del boletín]</p><p class="pt">[Tercer punto del boletín]</p></section>''' for k, pt in enumerate(SITE["boletin_partes"]))
    arch = "".join(f'''<div class="archive-row"><p class="m">{x(b['mes'])}</p><p class="r">{x(b['resumen'])}</p>{enlace('Leer boletín', b.get('enlace', '')) if b.get('enlace') else ''}</div>''' for b in boletines_publicos())
    body = f'''<section class="night"><div class="wrap band stack" style="gap:22px"><p class="eyebrow">Newsletter</p><h1 style="max-width:960px">Cada mes, lo que pasa en la red</h1><p class="lead">Un boletín mensual con tres partes: oportunidades, reuniones de la red y cultura de la red.</p>
<form class="nl-form" data-form data-endpoint="{e(SITE['newsletter_endpoint'])}" data-to="{e(SITE['correo'])}" data-subject="Quiero recibir el boletín" aria-label="Recibir el boletín">
<label class="vh" for="correo-boletin">Correo electrónico</label><input id="correo-boletin" type="email" required placeholder="tu@correo.com"><button class="btn btn-yellow" type="submit" style="font-size:18px">Recibir el boletín</button><p class="form-msg" role="status" style="flex:1 1 100%;margin:0"></p></form></div></section>
<section class="wrap" style="padding-top:64px;padding-bottom:24px"><div class="sec-head"><h2>Último boletín</h2><p>[Mes y año] · Boletín n.º [número]</p></div><div class="parts">{partes}</div></section>
<section class="wrap" style="padding-top:40px;padding-bottom:80px"><div class="sec-head" style="margin-bottom:8px"><h2>Boletines anteriores</h2></div>{arch}</section>'''
    page("newsletter.html", "Newsletter", "newsletter", body, "Boletín mensual de la red: oportunidades, reuniones y cultura.")


def p_unete():
    fondos = ["c0", "c1", "c2", "c3"]
    ben = "".join(f'<div class="benefit"><p class="n {fondos[k % 4]}" style="margin-top:2px">{k + 1}</p><div><h3>{x(b["titulo"])}</h3><p>{x(b["texto"])}</p></div></div>' for k, b in enumerate(SITE["beneficios"]))
    req = "".join(f'<p class="t">{x(t)}</p>' for t in SITE["requisitos"])

    def f(id_, label, ph, tipo="text", extra=""):
        return f'<div class="field"><label for="{id_}">{label}</label><input id="{id_}" type="{tipo}" placeholder="{e(ph)}" {extra}></div>'
    body = f'''<section class="night"><div class="wrap band stack" style="gap:24px;padding-top:72px;padding-bottom:72px"><p class="eyebrow">Únete</p><h1 style="font-size:clamp(40px,8vw,84px);line-height:1;max-width:960px">¿Eres periodista latinx en París? Este es tu espacio.</h1><p class="lead">Hacer periodismo en red es más fácil, más rico y menos solitario. Cuéntanos quién eres y te escribimos.</p></div></section>
<div class="wrap join-layout">
<div class="join-left">
<div class="stack" style="gap:14px"><p class="eyebrow">Requisitos <span class="tbc">[Por confirmar]</span></p>{req}</div>
<div class="stack" style="gap:16px"><p class="eyebrow">Qué recibes</p><div class="benefits">{ben}</div></div>
<div class="ask"><p class="eyebrow">Qué pedimos</p><p>{x(SITE['que_pedimos'])}</p></div>
</div>
<form class="form" data-form data-endpoint="{e(SITE['form_endpoint'])}" data-to="{e(SITE['correo'])}" data-subject="Solicitud para unirme a la RPLP" aria-label="Solicitud para unirse a la red">
<p class="ft">Cuéntanos quién eres</p>
{f('nombre', 'Nombre y apellido', 'Tu nombre', extra='required autocomplete="name"')}
{f('correo', 'Correo electrónico', 'tu@correo.com', 'email', 'required autocomplete="email"')}
{f('pais', 'País de origen', 'Tu país')}
{f('especialidad', 'Especialidades e idiomas', 'Por ejemplo: política, cultura; español, francés')}
{f('enlace', 'Enlace a tu trabajo', 'https://')}
<div class="field"><label for="mensaje">¿Qué buscas en la red?</label><textarea id="mensaje" rows="4"></textarea></div>
<div class="check"><input id="autorizo" type="checkbox"><label for="autorizo">Autorizo que mi perfil aparezca en el directorio de la red.</label></div>
<button class="btn btn-yellow" type="submit" style="font-size:18px;align-self:flex-start">Enviar solicitud</button>
<p class="form-msg" role="status"></p>
<p class="note">También puedes escribirnos a {e(SITE['correo'])}. Usamos tus datos solo para responder a tu solicitud.</p>
</form>
</div>'''
    page("unete.html", "Únete", "ninguno", body, "Solicita unirte a la Red de Periodistas de Latinoamérica en París.")


FAVICON = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="12" fill="#312D44"/><circle cx="18" cy="42" r="8" fill="#EC5B60"/><circle cx="26" cy="20" r="8" fill="#F7CA5A"/><circle cx="42" cy="38" r="8" fill="#3A5AF6"/><circle cx="50" cy="20" r="8" fill="#49A22E"/></svg>
'''

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    (OUT / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    for fn in (p_index, p_quienes, p_directorio, p_oportunidades, p_newsletter, p_unete):
        fn()
    print("Sitio generado en", OUT)
