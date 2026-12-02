"""Publicación programada de las Notas de ingeniería desde la copia revisada y aislada.

Lo ejecuta la tarea de Windows «Julianmolineris - Notas semanales» todos los días a las 9:00. Solo
despliega los días en que hay una nota nueva (los miércoles, según notas.json). Vive en
publicacion-julianmolineris/ y trabaja sobre publicacion-julianmolineris/sitio, nunca sobre la carpeta
de trabajo. La copia se actualiza solo con frontend/_notas/promover.py --confirmo-revision.

Recorrido:
  1. Integridad: la copia tiene que coincidir con MANIFIESTO.json, salvo las notas generadas. Si no
     coincide, no se despliega (código 2).
  2. Respaldo de los archivos generados y generación de las notas que ya tienen fecha.
  3. Sin notas nuevas: se restaura el respaldo y termina sin desplegar.
  4. Despliegue. Si falla: se restaura el respaldo; producción no cambió y la nota se reintenta en la
     próxima ejecución (código 1).
  5. Verificación de la URL pública de cada nota nueva. Si falla: se vuelve a promover el despliegue
     anterior, se restaura el respaldo y se reintenta en la próxima ejecución (código 1).
  6. Éxito: el manifiesto registra los archivos generados nuevos.

Pruebas, sin tocar producción:
  python publicacion_semanal.py --sitio <copia> --hoy 2026-12-09 --destino preview
  python publicacion_semanal.py --sitio <copia> --hoy 2026-12-09 --destino preview --simular-fallo deploy
  python publicacion_semanal.py --sitio <copia> --hoy 2026-12-09 --destino preview --simular-fallo verificacion
"""
import argparse, datetime as dt, fnmatch, hashlib, html, json, os, re, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

PUB = Path(__file__).resolve().parent
DOMINIO = 'https://julianmolineris.com'


def log(msg):
    linea = f'{dt.datetime.now().isoformat(timespec="seconds")} {msg}'
    print(linea, flush=True)
    with open(PUB / 'publicacion.log', 'a', encoding='utf-8') as f:
        f.write(linea + '\n')


def h(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def cuenta(rel):
    if '__pycache__' in rel:
        return False
    return not rel.startswith('.vercel/') or rel == '.vercel/project.json'


def estado(sitio):
    return {p.relative_to(sitio).as_posix(): h(p) for p in sorted(sitio.rglob('*'))
            if p.is_file() and cuenta(p.relative_to(sitio).as_posix())}


def vercel():
    v = shutil.which('vercel') or shutil.which('vercel.cmd')
    if not v:
        log('ERROR: no se encontró la CLI de Vercel')
        sys.exit(1)
    return v


def correr(args, sitio, timeout=600):
    r = subprocess.run([vercel()] + args, cwd=sitio, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=timeout)
    return r.returncode, (r.stdout or '') + (r.stderr or '')


def despliegue_actual(sitio):
    rc, out = correr(['inspect', DOMINIO.replace('https://', '')], sitio, 120)
    m = re.search(r'\bid\s+(dpl_\w+)', out)
    url = re.search(r'\burl\s+(https://\S+)', out)
    return (m.group(1) if m else None), (url.group(1) if url else None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sitio', default=str(PUB / 'sitio'))
    ap.add_argument('--manifiesto', help='por defecto MANIFIESTO.json junto al sitio')
    ap.add_argument('--hoy', help='fecha simulada (solo con --destino preview)')
    ap.add_argument('--destino', choices=['produccion', 'preview'], default='produccion')
    ap.add_argument('--forzar', action='store_true', help='desplegar aunque no haya notas nuevas')
    ap.add_argument('--simular-fallo', choices=['deploy', 'verificacion'])
    a = ap.parse_args()
    sitio = Path(a.sitio).resolve()
    manif_path = Path(a.manifiesto) if a.manifiesto else sitio.parent / ('MANIFIESTO.json' if sitio.name == 'sitio' else f'MANIFIESTO.{sitio.name}.json')
    if a.hoy and a.destino == 'produccion':
        sys.exit('--hoy solo se permite con --destino preview')
    if a.simular_fallo and a.destino == 'produccion' and not a.forzar:
        sys.exit('--simular-fallo en producción solo se permite con --forzar (prueba sin notas nuevas)')
    cerrojo = sitio.parent / f'.{sitio.name}.lock'
    try:
        fd = os.open(cerrojo, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(os.getpid()).encode()); os.close(fd)
    except FileExistsError:
        if time.time() - cerrojo.stat().st_mtime < 3600:
            log('otra publicación está en curso: no se hace nada'); sys.exit(0)
        cerrojo.unlink(); return main()
    try:
        sys.exit(publicar(a, sitio, manif_path))
    finally:
        cerrojo.unlink(missing_ok=True)


def publicar(a, sitio, manif_path):
    tag = f'[{a.destino}{" " + a.hoy if a.hoy else ""}{" simulación " + a.simular_fallo if a.simular_fallo else ""}]'
    m = json.loads(manif_path.read_text(encoding='utf-8'))
    generados = m['generados']
    gen = lambda rel: any(fnmatch.fnmatch(rel, g) for g in generados)
    # 1. Integridad
    ahora = estado(sitio)
    malos = [r for r, x in m['archivos'].items() if not gen(r) and ahora.get(r) != x]
    malos += [r for r in ahora if not gen(r) and r not in m['archivos']]
    if malos:
        log(f'{tag} ALTO: la copia no coincide con el manifiesto en {len(malos)} archivos ({", ".join(sorted(malos)[:8])}). No se despliega.')
        return 2
    # 2. Respaldo y generación
    respaldo = sitio.parent / 'respaldos' / f'{sitio.name}-{dt.datetime.now():%Y%m%d-%H%M%S}'
    previos = [r for r in ahora if gen(r)]
    for r in previos:
        d = respaldo / r; d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(sitio / r, d)

    def restaurar():
        for p in list(sitio.rglob('*')):
            rel = p.relative_to(sitio).as_posix()
            if p.is_file() and gen(rel) and rel not in previos:
                p.unlink()
        for r in previos:
            shutil.copy2(respaldo / r, sitio / r)
        ok = all(h(sitio / r) == ahora[r] for r in previos) and not [r for r in estado(sitio) if gen(r) and r not in previos]
        log(f'{tag} respaldo restaurado: {"verificado" if ok else "CON DIFERENCIAS"}')
        return ok

    antes = {Path(r).stem for r in previos if fnmatch.fnmatch(r, 'notas/*.html')}
    cmd = [sys.executable, str(sitio / '_notas' / 'publicar.py')] + (['--hasta', a.hoy] if a.hoy else [])
    r = subprocess.run(cmd, cwd=sitio, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        log(f'{tag} ERROR al generar: {r.stderr.strip()[-300:]}'); restaurar(); return 1
    notas = {n['slug']: n for n in json.loads((sitio / '_notas' / 'notas.json').read_text(encoding='utf-8'))}
    despues = {p.stem for p in (sitio / 'notas').glob('*.html')}
    nuevas = sorted(despues - antes, key=lambda s: notas[s]['fecha'])
    if not nuevas and not a.forzar:
        log(f'{tag} sin notas nuevas: no se despliega'); restaurar(); return 0
    log(f'{tag} notas nuevas: {", ".join(nuevas) or "(ninguna, --forzar)"}')
    # 3. Despliegue
    prev_id, prev_url = despliegue_actual(sitio) if a.destino == 'produccion' else (None, None)
    if a.destino == 'produccion' and not prev_id:
        log(f'{tag} ERROR: no se pudo leer el despliegue actual de producción; no se despliega'); restaurar(); return 1
    if a.simular_fallo == 'deploy':
        rc, out = 1, 'Error: fallo simulado del despliegue'
    else:
        rc, out = correr(['deploy', '--yes'] + (['--prod'] if a.destino == 'produccion' else []), sitio)
    dep = re.search(r'"url":\s*"(https://[^"]+\.vercel\.app)"', out) or re.search(r'(https://\S+\.vercel\.app)', out)
    dep_id = re.search(r'"id":\s*"(dpl_\w+)"', out)
    if rc or not dep:
        log(f'{tag} FALLÓ el despliegue (código {rc}): {out.strip().splitlines()[-1:] if out.strip() else ""}. Producción sin cambios.')
        restaurar(); return 1
    dep_url, dep_id = dep.group(1), dep_id.group(1) if dep_id else None
    log(f'{tag} desplegado {dep_id or dep_url}')
    # 4. Asignación del dominio (después de una vuelta atrás, Vercel puede no asignarlo solo)
    if a.destino == 'produccion':
        cur, _ = despliegue_actual(sitio)
        if dep_id and cur != dep_id:
            log(f'{tag} el dominio sigue en {cur}: se promueve {dep_id}')
            correr(['promote', dep_url, '--yes'], sitio, 300)
    # 5. Verificación
    fallos = []
    for slug in nuevas or ['']:
        ruta = f'/notas/{slug}.html' if slug else '/'
        esperado = notas[slug]['titulo'] if slug else '<title>'
        ok = False
        for intento in range(6):
            if a.simular_fallo == 'verificacion':
                break
            try:
                if a.destino == 'produccion':
                    req = urllib.request.Request(f'{DOMINIO}{ruta}?v={int(time.time())}', headers={'User-Agent': 'publicacion-notas', 'Cache-Control': 'no-cache'})
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        cuerpo = resp.read().decode('utf-8', 'replace'); codigo = resp.status
                else:
                    rc2, cuerpo = correr(['curl', ruta, '--deployment', dep_url, '--yes'], sitio, 120)
                    codigo = 200 if rc2 == 0 else rc2
                if codigo == 200 and (esperado in cuerpo or html.escape(esperado, quote=False) in cuerpo):
                    ok = True; break
            except Exception as e:  # noqa: BLE001
                cuerpo = str(e)
            time.sleep(10)
        log(f'{tag} verificación {ruta}: {"OK" if ok else "FALLÓ"}')
        if not ok:
            fallos.append(ruta)
    if fallos:
        if a.destino == 'produccion':
            log(f'{tag} se vuelve al despliegue anterior {prev_id}')
            rc3, out3 = correr(['promote', prev_url or prev_id, '--yes'], sitio, 300)
            cur, _ = despliegue_actual(sitio)
            log(f'{tag} vuelta atrás: {"OK" if cur == prev_id else "NO CONFIRMADA (" + str(cur) + ")"}')
        restaurar(); return 1
    # 6. Éxito
    nuevo_estado = estado(sitio)
    m['archivos'] = {r: x for r, x in m['archivos'].items() if not gen(r)} | {r: x for r, x in nuevo_estado.items() if gen(r)}
    m['ultima_publicacion'] = {'fecha': dt.datetime.now().isoformat(timespec='seconds'), 'destino': a.destino,
                               'despliegue': dep_id or dep_url, 'anterior': prev_id, 'notas': nuevas}
    manif_path.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding='utf-8')
    log(f'{tag} publicación completa: {", ".join(nuevas) or "sin notas nuevas"}')
    return 0


if __name__ == '__main__':
    main()
