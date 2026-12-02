# Cómo actualizar y publicar una nota

Esta es la única instrucción vigente. Todo se ejecuta desde la carpeta `frontend`.

1. **Escribir o corregir** la nota en `_notas/escribir_notas.py`. Cada nota es un bloque `nota(...)` con su slug, fecha de publicación (un miércoles), título, resumen, tema, portada y cuerpo. No edites `notas.json` ni `cuerpos/`: se regeneran solos. La portada va en `assets/notas/` (WebP, 1600 × 900).
2. **Revisar en local:** `python _notas/escribir_notas.py`, después `python _notas/publicar.py --hasta AAAA-MM-DD` con la fecha de la nota y abrí `notas.html`. La vista previa no se publica.
3. **Promover** la versión revisada: `python _notas/promover.py` muestra qué archivos cambian; si es lo esperado, `python _notas/promover.py --confirmo-revision`. Este paso vuelve las notas al estado de hoy antes de copiar.
4. **Registrar** en Git: commit y push del repo `frontend` (la carpeta `publicacion-julianmolineris/` no va al repo).

La tarea «Julianmolineris - Notas semanales» publica sola cada nota el día de su fecha, a partir de las 9:00, desde la copia promovida. Si no promovés, se publica la versión anterior. Si algo falla, producción queda como estaba y se reintenta al día siguiente; el registro está en `publicacion-julianmolineris/publicacion.log`.
