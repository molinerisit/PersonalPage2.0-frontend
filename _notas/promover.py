"""Promueve la versión revisada del sitio a la copia aislada que usa la publicación semanal.

  python _notas/promover.py                     # muestra qué cambiaría (no copia nada)
  python _notas/promover.py --confirmo-revision # copia y regenera el manifiesto

La carpeta frontend es el espacio de trabajo: borradores, cambios a medio hacer y notas sin revisar.
La tarea semanal NO la lee: publica solo desde ../../publicacion-julianmolineris/sitio, que cambia
únicamente cuando se ejecuta este script con --confirmo-revision. Antes de cada despliegue, la tarea
compara la copia con MANIFIESTO.json y se niega a desplegar si algo distinto de las notas generadas
cambió.
"""
import argparse, datetime as dt, fnmatch, hashlib, json, shutil, subprocess, sys
from pathlib import Path

FRONT = Path(__file__).resolve().parent.parent
PUB = FRONT.parent.parent / 'publicacion-julianmolineris'
SITIO = PUB / 'sitio'
# Lo que nunca se copia (además de lo que ignora .vercelignore)
EXCLUIR = ['.git', 'node_modules', '__pycache__', '*.pyc', 'alternativas', '_notas', '.claude', '.env*',
           'Edicionenlinea.html', 'package-lock.json', '.vercel/README.txt', 'java', 'support', '_documentos-pdf']
# De _notas solo viaja lo necesario para generar las notas
NOTAS = ['_notas/notas.json', '_notas/cuerpos', '_notas/publicar.py']
GENERADOS = ['notas/*.html', 'notas/feed.xml', 'notas.html', 'sitemap.xml', '_notas/*.log']


def es_generado(rel):
    return any(fnmatch.fnmatch(rel, g) for g in GENERADOS)


def excluido(rel):
    partes = rel.split('/')
    return any(fnmatch.fnmatch(p, x) for p in partes for x in EXCLUIR) or any(fnmatch.fnmatch(rel, x) for x in EXCLUIR)


def archivos_trabajo():
    out = {}
    for p in FRONT.rglob('*'):
        if p.is_file():
            rel = p.relative_to(FRONT).as_posix()
            if not excluido(rel) or any(rel == n or rel.startswith(n + '/') for n in NOTAS):
                if '__pycache__' not in rel:
                    out[rel] = p
    return out


def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def cuenta(rel):
    """Archivos que forman parte de la copia (la CLI de Vercel escribe su propio caché en .vercel/)."""
    if '__pycache__' in rel:
        return False
    return not rel.startswith('.vercel/') or rel == '.vercel/project.json'


def manifiesto(raiz):
    out = {}
    for p in sorted(raiz.rglob('*')):
        rel = p.relative_to(raiz).as_posix()
        if p.is_file() and cuenta(rel):
            out[rel] = h(p)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--confirmo-revision', action='store_true', help='copiar de verdad (sin esto solo muestra diferencias)')
    a = ap.parse_args()
    # Deja las notas generadas en el estado de hoy: una vista previa con --hasta no debe viajar a la copia.
    subprocess.run([sys.executable, str(FRONT / '_notas' / 'escribir_notas.py')], cwd=FRONT, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, str(FRONT / '_notas' / 'publicar.py')], cwd=FRONT, check=True, stdout=subprocess.DEVNULL)
    nuevos = archivos_trabajo()
    actual = json.loads((PUB / 'MANIFIESTO.json').read_text(encoding='utf-8'))['archivos'] if (PUB / 'MANIFIESTO.json').exists() else {}
    hn = {r: h(p) for r, p in nuevos.items()}
    cambian = sorted(r for r in hn if actual.get(r) != hn[r])
    salen = sorted(r for r in actual if r not in hn)
    print(f'{len(hn)} archivos en la versión de trabajo; cambian {len(cambian)}, se quitan {len(salen)}.')
    for r in cambian[:60]:
        print('  ~' if r in actual else '  +', r)
    for r in salen[:60]:
        print('  -', r)
    if not a.confirmo_revision:
        print('\nNo se copió nada. Revisá la lista y, si es lo que querés publicar, repetí con --confirmo-revision.')
        return
    PUB.mkdir(exist_ok=True)
    nuevo = PUB / 'sitio.nuevo'
    if nuevo.exists():
        shutil.rmtree(nuevo)
    for rel, p in nuevos.items():
        d = nuevo / rel
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, d)
    if (FRONT / '_notas' / 'publicacion_semanal.py').exists():
        shutil.copy2(FRONT / '_notas' / 'publicacion_semanal.py', PUB / 'publicacion_semanal.py')
    anterior = PUB / 'sitio.anterior'
    if SITIO.exists():
        if anterior.exists():
            shutil.rmtree(anterior)
        SITIO.rename(anterior)
        if (PUB / 'MANIFIESTO.json').exists():
            shutil.copy2(PUB / 'MANIFIESTO.json', PUB / 'MANIFIESTO.anterior.json')
    nuevo.rename(SITIO)
    try:
        head = subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=FRONT, capture_output=True, text=True).stdout.strip()
        sucios = len([l for l in subprocess.run(['git', 'status', '--porcelain', '.'], cwd=FRONT, capture_output=True, text=True).stdout.splitlines() if l.strip()])
    except OSError:
        head, sucios = '?', -1
    m = {'promovido': dt.datetime.now().isoformat(timespec='seconds'), 'origen': str(FRONT), 'git_head': head,
         'archivos_sin_commit_en_origen': sucios, 'generados': GENERADOS, 'archivos': manifiesto(SITIO)}
    (PUB / 'MANIFIESTO.json').write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding='utf-8')
    print(f'\nPromovido a {SITIO} ({len(m["archivos"])} archivos). Copia anterior: {anterior.name}.')
    if sucios:
        print(f'Aviso: el origen tiene {sucios} archivos sin commit. La copia queda igual, pero conviene hacer commit de lo promovido.')


if __name__ == '__main__':
    main()
