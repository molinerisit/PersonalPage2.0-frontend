"""Genera los PDF técnicos descargables del portfolio desde estas fuentes HTML.

  python _documentos-pdf/generar.py ms-validacion ajo-validacion   # solo los indicados
  python _documentos-pdf/generar.py --todos
  python _documentos-pdf/generar.py --comparar ajo-arquitectura     # genera en temporal y compara el texto con el publicado

Salida: docs/<nombre>.pdf (desde la carpeta frontend). Requiere Google Chrome; PyMuPDF solo para --comparar y el conteo de páginas.
"""
import argparse, shutil, subprocess, sys, tempfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DOCS = AQUI.parent / 'docs'
NOMBRES = {
    'ajo-arquitectura': 'Ajolote_arquitectura_y_decisiones',
    'ajo-validacion': 'Ajolote_validacion_y_casos',
    'lhi-rendimiento': 'LaHoraInquieta_rendimiento_y_memoria',
    'ms-entrega': 'MetalSimple_guia_de_entrega',
    'ms-propuesta': 'MetalSimple_propuesta_publica',
    'ms-validacion': 'MetalSimple_decisiones_y_validacion',
}


def chrome():
    for c in [shutil.which('chrome'), r'C:\Program Files\Google\Chrome\Application\chrome.exe',
              r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe']:
        if c and Path(c).exists():
            return c
    sys.exit('No se encontró Chrome')


def pdf(fuente, destino):
    perfil = tempfile.mkdtemp(prefix='pdf-chrome-')
    subprocess.run([chrome(), '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--run-all-compositor-stages-before-draw',
                    '--virtual-time-budget=15000', f'--user-data-dir={perfil}', f'--print-to-pdf={destino}', fuente.as_uri()],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    shutil.rmtree(perfil, ignore_errors=True)
    numerar(destino)


def numerar(destino):
    """Número de página «i/n» abajo a la derecha, igual que en los PDF publicados (Arial 7 pt, #222222)."""
    import pymupdf
    d = pymupdf.open(destino)
    n = len(d)
    for i, pg in enumerate(d, 1):
        t = f'{i}/{n}'
        ancho = pymupdf.get_text_length(t, fontname='helv', fontsize=7)
        pg.insert_text((549.9 - ancho, 826.0), t, fontname='helv', fontsize=7, color=(0x22 / 255,) * 3)
    d.save(str(destino) + '.tmp')
    d.close()
    Path(str(destino) + '.tmp').replace(destino)


def texto(p):
    import pymupdf
    d = pymupdf.open(p)
    return len(d), ' '.join(' '.join(pg.get_text().split()) for pg in d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('docs', nargs='*')
    ap.add_argument('--todos', action='store_true')
    ap.add_argument('--comparar', action='store_true')
    a = ap.parse_args()
    lista = list(NOMBRES) if a.todos else a.docs
    for k in lista:
        if k not in NOMBRES:
            sys.exit(f'{k}: no existe. Opciones: {", ".join(NOMBRES)}')
        fuente = AQUI / f'{k}.html'
        if a.comparar:
            tmp = Path(tempfile.mkdtemp()) / 'x.pdf'
            pdf(fuente, tmp)
            n1, t1 = texto(tmp); n2, t2 = texto(DOCS / f'{NOMBRES[k]}.pdf')
            print(f'{k}: {"igual" if t1 == t2 else "DISTINTO"} al publicado ({n1} y {n2} páginas)')
            continue
        destino = DOCS / f'{NOMBRES[k]}.pdf'
        pdf(fuente, destino)
        try:
            print(f'{destino.name}: {texto(destino)[0]} página(s)')
        except ImportError:
            print(destino.name)


if __name__ == '__main__':
    main()
