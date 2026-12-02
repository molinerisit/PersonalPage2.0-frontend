"""Notas de ingeniería: publica las notas cuya fecha ya llegó.

  python _notas/publicar.py            # genera notas.html, notas/*.html, notas/feed.xml y sitemap.xml
  python _notas/publicar.py --deploy   # además, si hay una nota nueva, despliega a producción con Vercel
  python _notas/publicar.py --hasta 2027-02-17   # vista previa local con notas futuras (no desplegar así)

Fuente: _notas/notas.json (metadatos) y _notas/cuerpos/<slug>.html (texto). La carpeta _notas no se publica
(.vercelignore). Las notas con fecha futura no se generan: no existen en el sitio hasta su día.
La tarea programada de Windows «Julianmolineris - Notas semanales» corre este script con --deploy los miércoles.
"""
import argparse, datetime as dt, html, json, re, shutil, subprocess, sys
from pathlib import Path

FRONT = Path(__file__).resolve().parent.parent
SRC = FRONT / '_notas'
OUT = FRONT / 'notas'
SITE = 'https://julianmolineris.com'
LOG = SRC / 'publicacion.log'
MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
BASE_SITEMAP = ['/', '/proyectos.html', '/capacidades.html', '/notas.html', '/ajolote.html', '/metalsimple.html', '/wazai.html',
                '/hora-inquieta.html', '/enfrio.html', '/cv.html', '/cv-en.html']


def fecha_larga(f):
    d = dt.date.fromisoformat(f)
    return f'{d.day} de {MESES[d.month - 1]} de {d.year}'


def cabecera(raiz, actual):
    return f'''  <a class="skip" href="#main">Saltar al contenido</a>
  <header class="head">
    <div class="wrap">
      <a class="brand" href="{raiz}index.html" aria-label="Julian Molineris, inicio"><img src="{raiz}assets/marca/wordmark-36.webp" srcset="{raiz}assets/marca/wordmark-36.webp 1x, {raiz}assets/marca/wordmark-72.webp 2x, {raiz}assets/marca/wordmark-108.webp 3x" width="312" height="36" alt="" /></a>
      <nav class="nav" id="nav" aria-label="Principal">
        <a href="{raiz}proyectos.html">Proyectos</a>
        <a href="{raiz}capacidades.html">Capacidades</a>
        <a href="{raiz}notas.html"{' aria-current="page"' if actual else ''}>Notas</a>
        <a href="{raiz}index.html#sobre-mi">Sobre mí</a>
        <a href="{raiz}index.html#contacto">Contacto</a>
      </nav>
      <div class="head-tools">
        <div class="lang" role="group" aria-label="Idioma"><button type="button" data-lang="es" aria-pressed="true">ES</button><button type="button" data-lang="en" aria-pressed="false">EN</button></div>
        <a class="btn-cv" href="{raiz}cv.html">CV</a>
        <button class="menu-btn" type="button" aria-expanded="false" aria-controls="nav" aria-label="Menú"><span></span><span></span><span></span></button>
      </div>
    </div>
  </header>'''


def pie(raiz):
    return f'''  <footer class="foot">
    <div class="wrap">
      <span>© <span id="yr">2026</span> Julian Matías Molineris, Rosario</span>
      <nav aria-label="Pie"><a href="{raiz}proyectos.html">Proyectos</a><a href="{raiz}notas.html">Notas</a><a href="{raiz}index.html#contacto">Contacto</a><a href="https://linkedin.com/in/julianmolineris" rel="noopener">LinkedIn</a><a href="{raiz}notas/feed.xml">RSS</a></nav>
    </div>
  </footer>
  <script src="{raiz}assets/site.js?v=21" defer></script>'''


def head(raiz, titulo, desc, url, imagen, tipo, extra=''):
    return f'''<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <link rel="icon" href="/favicon.ico?v=jm2" sizes="any" />
  <link rel="icon" type="image/png" sizes="32x32" href="/assets/identidad/favicon-32x32.png?v=jm2" />
  <link rel="apple-touch-icon" sizes="180x180" href="/assets/identidad/apple-touch-icon.png?v=jm2" />
  <title>{html.escape(titulo)}</title>
  <meta name="description" content="{html.escape(desc)}" />
  <link rel="canonical" href="{url}" />
  <link rel="alternate" type="application/rss+xml" title="Notas de ingeniería · Julian Molineris" href="{SITE}/notas/feed.xml" />
  <meta property="og:type" content="{tipo}" />
  <meta property="og:url" content="{url}" />
  <meta property="og:title" content="{html.escape(titulo)}" />
  <meta property="og:description" content="{html.escape(desc)}" />
  <meta property="og:image" content="{imagen}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="theme-color" content="#FFFFFF" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wdth,wght@75..100,400..700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="{raiz}assets/site.css?v=27" />
  <link rel="stylesheet" href="{raiz}assets/notas.css?v=1" />
{extra}</head>'''


def pagina_nota(n, todas):
    url = f'{SITE}/notas/{n["slug"]}.html'
    img = f'{SITE}/assets/notas/{n["portada"]}'
    cuerpo = (SRC / 'cuerpos' / f'{n["slug"]}.html').read_text(encoding='utf-8')
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": n['titulo'], "description": n['resumen'],
          "datePublished": n['fecha'], "dateModified": n['fecha'], "image": img, "url": url, "inLanguage": "es",
          "author": {"@type": "Person", "name": "Julian Matías Molineris", "url": SITE},
          "mainEntityOfPage": url}
    extra = f'  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
    i = [x['slug'] for x in todas].index(n['slug'])
    prev = todas[i - 1] if i > 0 else None
    sig = todas[i + 1] if i + 1 < len(todas) else None
    nav = '<nav class="nota-nav" aria-label="Más notas">'
    nav += f'<a href="{prev["slug"]}.html"><span>Anterior</span>{html.escape(prev["titulo"])}</a>' if prev else '<span></span>'
    nav += f'<a class="sig" href="{sig["slug"]}.html"><span>Siguiente</span>{html.escape(sig["titulo"])}</a>' if sig else '<span></span>'
    nav += '</nav>'
    rel = ''.join(f'<a class="btn btn-line" href="../{h}">{html.escape(t)}</a>' for t, h in n.get('enlaces', []))
    return f'''{head('../', n['titulo'] + ' | Notas de ingeniería', n['resumen'], url, img, 'article', extra)}
<body data-page-lang="es" data-alt-href="../index.html?lang=en">
{cabecera('../', True)}
  <main id="main">
    <article class="nota">
      <div class="wrap">
        <p class="crumbs"><a href="../index.html">Inicio</a> / <a href="../notas.html">Notas de ingeniería</a></p>
        <header class="nota-head">
          <p class="nota-meta"><time datetime="{n['fecha']}">{fecha_larga(n['fecha'])}</time> · {n['lectura']} min de lectura · {html.escape(n['tema'])}</p>
          <h1 class="h1">{html.escape(n['titulo'])}</h1>
          <p class="lead">{html.escape(n['resumen'])}</p>
        </header>
        <figure class="nota-portada"><img src="../assets/notas/{n['portada']}" width="1600" height="900" alt="{html.escape(n['alt'])}" /></figure>
        <div class="nota-cuerpo">
{cuerpo}
        </div>
        <aside class="nota-cierre">
          <p><b>Sobre esta nota.</b> Escribo sobre problemas reales de los productos que desarrollo. Las cifras salen de pruebas, registros o mediciones; cuando algo es una estimación o está en desarrollo, lo digo.</p>
          <div class="btns">{rel}<a class="btn btn-ink" href="../index.html#contacto">Hablemos</a></div>
        </aside>
        {nav}
      </div>
    </article>
  </main>
{pie('../')}
</body>
</html>
'''


def pagina_indice(pub):
    items = []
    for n in reversed(pub):
        items.append(f'''          <article class="nota-item">
            <a class="nota-item-img" href="notas/{n['slug']}.html" tabindex="-1" aria-hidden="true"><img loading="lazy" src="assets/notas/{n['portada']}" width="1600" height="900" alt="" /></a>
            <div>
              <p class="nota-meta"><time datetime="{n['fecha']}">{fecha_larga(n['fecha'])}</time> · {html.escape(n['tema'])} · {n['lectura']} min</p>
              <h2><a href="notas/{n['slug']}.html">{html.escape(n['titulo'])}</a></h2>
              <p>{html.escape(n['resumen'])}</p>
            </div>
          </article>''')
    desc = 'Notas de ingeniería de Julian Molineris: problemas reales de sistemas de caja, integraciones con hardware, sincronización offline y rendimiento, con decisiones y resultados medidos.'
    return f'''{head('', 'Notas de ingeniería | Julian Molineris', desc, SITE + '/notas.html', SITE + '/assets/img/og.jpg', 'website')}
<body data-page-lang="es" data-alt-href="index.html?lang=en">
{cabecera('', True)}
  <main id="main">
    <section class="page-hero">
      <div class="wrap">
        <p class="crumbs"><a href="index.html">Inicio</a> / <span>Notas de ingeniería</span></p>
        <h1 class="h1">Notas de ingeniería</h1>
        <p class="lead" style="margin-top:16px">Problemas reales de los productos que desarrollo y cómo los resolví: qué decidí, qué medí y qué sigue pendiente. Una nota nueva cada miércoles.</p>
        <p class="nota-meta" style="margin-top:14px"><a href="notas/feed.xml">Suscribirse por RSS</a></p>
      </div>
    </section>
    <section class="sec tight">
      <div class="wrap notas-lista">
{chr(10).join(items)}
      </div>
    </section>
  </main>
{pie('')}
</body>
</html>
'''


def feed(pub):
    items = ''.join(f'''
    <item><title>{html.escape(n['titulo'])}</title><link>{SITE}/notas/{n['slug']}.html</link><guid>{SITE}/notas/{n['slug']}.html</guid>
      <pubDate>{dt.datetime.fromisoformat(n['fecha'] + 'T12:00:00-03:00').strftime('%a, %d %b %Y %H:%M:%S -0300')}</pubDate><description>{html.escape(n['resumen'])}</description></item>''' for n in reversed(pub))
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <title>Notas de ingeniería · Julian Molineris</title><link>{SITE}/notas.html</link>
  <description>Problemas reales de software, hardware e integraciones, con decisiones y resultados.</description><language>es</language>{items}
</channel></rss>
'''


def sitemap(pub, hoy):
    urls = [(SITE + u, hoy) for u in BASE_SITEMAP] + [(f'{SITE}/notas/{n["slug"]}.html', n['fecha']) for n in pub]
    body = ''.join(f'\n  <url><loc>{u}</loc><lastmod>{f}</lastmod></url>' for u, f in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}\n</urlset>\n'


def log(msg):
    with LOG.open('a', encoding='utf-8') as f:
        f.write(f'{dt.datetime.now().isoformat(timespec="seconds")} {msg}\n')
    print(msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--deploy', action='store_true')
    ap.add_argument('--hasta', help='fecha límite (vista previa local)')
    a = ap.parse_args()
    hoy = dt.date.today().isoformat()
    limite = a.hasta or hoy
    notas = sorted(json.loads((SRC / 'notas.json').read_text(encoding='utf-8')), key=lambda n: n['fecha'])
    pub = [n for n in notas if n['fecha'] <= limite]
    OUT.mkdir(exist_ok=True)
    antes = {p.stem for p in OUT.glob('*.html')}
    for p in OUT.glob('*.html'):
        if p.stem not in {n['slug'] for n in pub}:
            p.unlink()
    for n in pub:
        (OUT / f'{n["slug"]}.html').write_text(pagina_nota(n, pub), encoding='utf-8')
    (FRONT / 'notas.html').write_text(pagina_indice(pub), encoding='utf-8')
    (OUT / 'feed.xml').write_text(feed(pub), encoding='utf-8')
    (FRONT / 'sitemap.xml').write_text(sitemap(pub, hoy), encoding='utf-8')
    nuevas = [n['slug'] for n in pub if n['slug'] not in antes]
    log(f'publicadas {len(pub)}/{len(notas)} (límite {limite}); nuevas: {", ".join(nuevas) or "ninguna"}')
    if a.deploy:
        sys.exit('--deploy ya no se usa: la publicación sale de la copia revisada con publicacion_semanal.py (ver promover.py).')
    if False:
        if a.hasta:
            sys.exit('No se despliega una vista previa con --hasta.')
        if not nuevas:
            log('sin notas nuevas: no se despliega')
            return
        vercel = shutil.which('vercel') or shutil.which('vercel.cmd')
        if not vercel:
            log('ERROR: no se encontró la CLI de Vercel'); sys.exit(1)
        r = subprocess.run([vercel, 'deploy', '--prod', '--yes'], cwd=FRONT, capture_output=True, text=True)
        log(f'vercel deploy --prod: código {r.returncode} {(r.stdout or r.stderr).strip().splitlines()[-1:]}')
        sys.exit(r.returncode)


if __name__ == '__main__':
    main()
