"""Fuente de las 12 notas (metadatos + cuerpos). Regenera _notas/notas.json y _notas/cuerpos/*.html.
Fuentes de cada afirmación: Desktop/LINKEDIN_CONTENT_PACK_2026/FUENTES_Y_EVIDENCIAS.md."""
import json
from pathlib import Path
SRC = Path(__file__).resolve().parent
(SRC / 'cuerpos').mkdir(exist_ok=True)

def fig(img, cap, vertical=False):
    return f'<figure{" class=\"vertical\"" if vertical else ""}><img loading="lazy" src="../assets/notas/{img}" alt="{cap}" /><figcaption>{cap}</figcaption></figure>'

NOTAS = []
def nota(slug, fecha, titulo, resumen, tema, portada, alt, enlaces, cuerpo):
    palabras = len(cuerpo.split())
    NOTAS.append(dict(slug=slug, fecha=fecha, titulo=titulo, resumen=resumen, tema=tema, portada=portada, alt=alt,
                      enlaces=enlaces, lectura=max(3, round(palabras / 200))))
    (SRC / 'cuerpos' / f'{slug}.html').write_text(cuerpo.strip() + '\n', encoding='utf-8')

AJO = [('Caso Ajolote', 'ajolote.html')]
MS = [('Caso MetalSimple', 'metalsimple.html')]

# ── 1 ──────────────────────────────────────────────────────────────────────
nota('caja-que-vende-sin-internet', '2026-12-02', 'Cómo diseñé una caja que sigue vendiendo sin internet',
     'Offline-first en un mostrador real: un dueño para cada dato, operaciones idempotentes, conflictos visibles y una factura que no frena el cobro.',
     'Arquitectura', 'n01-portada.webp', 'Diagrama de una caja que vende sin conexión y sincroniza con la API', AJO, f'''
<p>Un sábado a la mañana hay fila en la caja y se corta internet. Si el sistema necesita un servidor en la nube para registrar cada cobro, la respuesta es simple y mala: no se vende. Y en un comercio, una caja parada no es un detalle técnico: es gente que se va.</p>
<p>Así funcionaba la primera versión de Ajolote, el sistema de gestión comercial que desarrollo y que se usa todos los días en un autoservicio desde marzo de 2025. Era una aplicación web: si se cortaba la conexión, se cortaba la caja. Esta nota cuenta cómo cambié eso.</p>
<h2>La decisión central: la caja vende contra su propia base</h2>
<p>La arquitectura actual invierte la dependencia. <strong>La caja guarda cada venta primero en su base local y sincroniza con la nube cuando puede.</strong> Eso se llama <em>offline-first</em>. Suena simple, pero trae preguntas difíciles:</p>
<ul><li>Si dos cajas venden el mismo producto sin conexión, ¿cuál es el stock real?</li><li>Si la caja reintenta enviar una venta porque no recibió respuesta, ¿cómo evito que quede registrada dos veces?</li><li>Si el dueño cambia un precio mientras una caja está sin internet, ¿qué precio vale?</li></ul>
{fig('a2-arquitectura.webp', 'Arquitectura de Ajolote: cajas con SQLite, API en FastAPI, PostgreSQL, panel web y servicios externos.')}
<p>Las piezas: una caja de escritorio en Electron con SQLite, una API en Python con FastAPI y PostgreSQL, un panel web en Next.js para el dueño y una app Android en Flutter que también guarda datos localmente.</p>
<h2>Cada dato tiene un dueño</h2>
<p>La primera regla que escribí fue de negocio, no de código: <strong>el precio lo gobierna la nube y el stock lo gobierna la caja</strong>. El precio se decide en un solo lugar, el panel, y baja a las cajas. El stock cambia por lo que pasa en el mostrador, y la caja es la fuente de verdad sobre lo que vendió.</p>
<p>Sin una regla así, cualquier sincronización termina en «la última escritura gana», que en la práctica significa «algo se pierde y nadie se entera».</p>
<h2>No se sincroniza el stock: se sincronizan operaciones</h2>
<p>Al principio la caja subía su stock total. Con una caja funciona; con dos, una pisa a la otra. El cambio fue dejar de enviar «el stock es 45» y enviar «vendí 2 unidades del producto X». Cada operación lleva un identificador único generado en la caja, el tipo, la caja, la terminal, el usuario y la fecha, y el servidor la aplica <strong>una sola vez</strong>. Cómo se garantiza eso lo cuento en la nota de la semana que viene.</p>
<h2>Los conflictos se muestran, no se esconden</h2>
<p>Hay un caso que las operaciones no resuelven solas: los conteos. Me pasó en producción: el panel contó 500 unidades, la caja contó 200 y el sistema mostró 700, porque el conteo del panel había viajado como si fuera una diferencia. La corrección fue tratar cada conteo como un valor absoluto con una «versión base». Si llega un conteo hecho sobre un estado viejo, no se aplica a ciegas: queda como conflicto visible para que alguien decida.</p>
<h2>Lo que depende de terceros va a una cola</h2>
<p>La factura electrónica depende del servicio fiscal. Si la factura fuera parte del cobro, una caída de ese servicio dejaría la caja parada otra vez. Por eso la venta se cierra en la caja, sube a la API cuando hay conexión y la factura entra en una cola con reintentos espaciados. Antes de pedir un comprobante nuevo, el sistema consulta si el anterior ya se autorizó.</p>
{fig('a2-secuencia.webp', 'Una venta sin conexión, desde la caja hasta la factura.')}
<h2>Cómo lo pruebo</h2>
<p>Una arquitectura así se rompe en los bordes, así que la prueba apunta a los bordes:</p>
<ul><li>4 suites de punta a punta con 115 verificaciones, que hacen correr el código real de sincronización de la caja contra la API y PostgreSQL (medición del 18/11/2026);</li><li>44 de 50 escenarios de resiliencia con evidencia aprobada al 18/11/2026: cortes de red, respuestas perdidas, dos cajas vendiendo a la vez;</li><li>un laboratorio de certificación con una PC de caja física, donde apareció un defecto que ninguna prueba automática había detectado.</li></ul>
<h2>Ventajas, costos y pendientes</h2>
<p><strong>Ventajas:</strong> la caja vende sin conexión, los reintentos son seguros y los conflictos quedan a la vista. <strong>Costos:</strong> más tablas y estados, el panel ve el stock con la demora de la sincronización y los conteos que chocan se resuelven a mano. <strong>Pendiente:</strong> seis escenarios de resiliencia todavía no tienen evidencia aprobada.</p>
<p>Si tuviera que resumirlo: diseñá cada operación para que se pueda repetir sin hacer daño, y nunca resuelvas un conflicto en silencio.</p>
''')

# ── 2 ──────────────────────────────────────────────────────────────────────
nota('evitar-ventas-duplicadas-sincronizacion-offline', '2026-12-09', 'Cómo evitar ventas duplicadas al sincronizar una caja offline',
     'Doble clic, Enter repetido, reintentos después de un corte y dos cajas a la vez: las cuatro formas en que una venta se duplica y cómo las cerré.',
     'Sincronización', 'n02-portada.webp', 'Operación con identificador único que el servidor aplica una sola vez', AJO, f'''
<p>En un sistema que trabaja sin conexión, la pregunta importante no es «¿esto va a llegar?». Es «¿qué pasa si llega dos veces?». En una caja, una venta duplicada significa stock descontado de más, un cierre de caja que no cuadra y, si hay factura, un comprobante de más.</p>
<p>En Ajolote encontré cuatro caminos por los que una venta podía duplicarse. Cada uno se cerró con una decisión distinta.</p>
<h2>1. El cajero aprieta dos veces</h2>
<p>Un Enter repetido, un doble clic o un reintento después de un corte de luz pueden mandar el mismo pedido de venta dos veces. La solución es que cada pedido lleve un identificador de solicitud generado en la pantalla. Antes de crear la venta, el sistema busca si ya existe una con ese identificador: si existe, devuelve la que ya estaba en lugar de crear otra.</p>
<p>Ese control se hace dos veces: antes de entrar a la sección crítica y otra vez adentro, porque dos pedidos iguales simultáneos pueden pasar juntos el primer control.</p>
<h2>2. Dos escrituras al mismo tiempo en la misma caja</h2>
<p>La caja no recibe ventas solo del cajero: también puede recibirlas desde el celular o desde una acción remota. SQLite trabaja con una sola conexión de escritura, y dos ventas simultáneas se pisaban: una fallaba al abrir la transacción y la otra podía quedar guardada mientras la pantalla informaba un error.</p>
<p>La corrección fue serializar las escrituras con un bloqueo de escritura propio: la venta, el cobro y el movimiento de stock pasan de a uno. Y la transacción se abre dentro del manejo de errores, para que una base bloqueada devuelva un mensaje que el cajero pueda leer, no una excepción cruda.</p>
<h2>3. La respuesta del servidor se pierde</h2>
<p>Este es el caso clásico de los sistemas distribuidos. La caja envía la venta, el servidor la guarda, pero la respuesta no llega. La caja no sabe si la venta llegó, así que la reenvía.</p>
<p>Para que eso sea seguro, cada venta y cada operación de stock tienen una identidad desde que nacen en la caja. En PostgreSQL, un índice único sobre el comercio y ese identificador, más un <code>INSERT … ON CONFLICT DO NOTHING</code>, hacen que el segundo intento no tenga efecto.</p>
<pre><code>INSERT INTO stock_operaciones (tenant_id, op_id, producto_id, delta, ...)
VALUES (...)
ON CONFLICT (tenant_id, op_id) DO NOTHING;</code></pre>
<p>Es un ejemplo simplificado, no el código de producción. La idea es que la operación sea <strong>idempotente</strong>: aplicarla una o diez veces deja el mismo resultado.</p>
{fig('p04-idempotencia.webp', 'Una operación que llega dos veces no se aplica dos veces; los conteos que chocan quedan visibles.', True)}
<h2>4. Dos terminales con la misma caja</h2>
<p>El cuarto caso lo encontré en el laboratorio de certificación: dos instalaciones configuradas, por error, con la misma caja. El filtro que evitaba que una caja recibiera de vuelta sus propias operaciones las trataba como si fueran una sola, y una terminal dejaba de recibir el stock que vendía la otra.</p>
<p>La corrección separa dos conceptos que yo había mezclado: la <strong>caja</strong>, que es comercial (en qué punto de venta se cobró), y la <strong>terminal</strong>, que es técnica (qué instalación hizo la operación). Cada instalación tiene su propio identificador, y el sistema decide qué devolver según la terminal, no según la caja. Está validada en el laboratorio y se publica con la próxima versión certificada.</p>
<h2>Cómo lo valido</h2>
<ul><li>24 verificaciones de punta a punta con el código real de la caja contra la API y PostgreSQL (corridas del 13, 16 y 18/11/2026);</li><li>pruebas automatizadas de venta idempotente en la integración continua; las de dos terminales con la misma caja están en la rama de la corrección, todavía sin publicar;</li><li>escenarios del laboratorio con dos cajas reales vendiendo a la vez (CON-01, aprobado el 26/11/2026).</li></ul>
<h2>Lo que me llevo</h2>
<p>Las ventas duplicadas casi nunca vienen de un solo lugar. Vienen de la pantalla, de la base local, de la red y de la configuración. Por eso la defensa no es un control: es una identidad que acompaña a cada operación desde que nace hasta que llega a la base.</p>
''')

# ── 3 ──────────────────────────────────────────────────────────────────────
nota('integrar-balanza-rs232-con-sistema-de-caja', '2026-12-16', 'Qué aprendí integrando una balanza RS-232 con un sistema de caja',
     'Un módulo con ESP32-C3 para que las balanzas que ya tiene un comercio envíen el peso a la caja por Wi-Fi: firmware, pruebas en banco y límites reales.',
     'Hardware', 'n03-portada.webp', 'Módulo de balanza con ESP32-C3 y MAX3232 dentro de la carcasa', [('Caso Ajolote · hardware', 'ajolote.html#balanza')], f'''
<p>Muchas balanzas de comercio pesan perfecto pero no hablan con ninguna computadora moderna. Tienen salida serie RS-232 y las PC de hoy no traen ese puerto. Reemplazarlas es caro. En una carnicería o una verdulería, eso significa tipear el peso a mano: lento y con errores.</p>
<p>Para Ajolote diseñé un módulo que conecta esas balanzas a la caja por Wi-Fi. Esta nota cuenta qué aprendí, desde el cable hasta la venta.</p>
<h2>El camino más corto</h2>
<p>La primera decisión fue dónde no poner la nube. Una pesada no puede depender de internet ni de la latencia de un servidor lejano. El recorrido quedó así:</p>
<p><strong>balanza → conversor MAX3232 → ESP32-C3 → red local → caja</strong></p>
<p>El MAX3232 convierte los niveles de RS-232 a los 3,3 V del microcontrolador. El ESP32-C3 lee la trama, la interpreta y publica el peso en una API REST local. La nube queda como algo opcional, para telemetría, nunca en el camino de la venta.</p>
{fig('p07-balanza.webp', 'Foto real del prototipo y resultados de la prueba de 2 horas en banco.', True)}
<h2>Que el cajero no configure nada</h2>
<p>Pedirle a alguien en el mostrador que escriba una dirección IP es garantía de llamada de soporte. Por eso la caja encuentra el módulo sola en la red, por difusión UDP y mDNS. Para que nadie en la red pueda cambiar la configuración del módulo, los comandos de administración van firmados con HMAC-SHA256 y un valor de un solo uso.</p>
<h2>Leer un sensor sin perder tramas</h2>
<p>El módulo también mide su temperatura con un sensor DS18B20 por 1-Wire. El problema: 1-Wire exige tiempos de microsegundos, y una lectura bloqueante podía demorar la lectura de la balanza.</p>
<p>La solución fue implementar 1-Wire sin librería y sin bloquear: lee cada 5 segundos y solo los fragmentos más cortos del protocolo van en sección crítica. Además valida el CRC, la presencia del sensor, el valor de arranque de 85 °C y los saltos imposibles. Un sensor auxiliar nunca puede degradar la función principal.</p>
<h2>Del lado de la caja: no reusar un peso viejo</h2>
<p>En la caja apareció un riesgo menos obvio: si entre una pesada y la siguiente la balanza no vuelve a cero, el sistema podría reusar la lectura anterior. La regla quedó explícita: el precio sale del producto elegido en la caja y la balanza aporta solo el peso estable; entre una pesada y otra tiene que volver a cero. Esa regla tiene su propia prueba automática.</p>
<h2>La prueba en banco</h2>
<p>Con una balanza Kretz Novel real, el módulo y la caja conectados por la red local, corrí una prueba continua de 2 horas el 17/11/2026, con el firmware 2.3.1:</p>
<div class="tabla"><table><tr><th>Medida</th><th>Resultado</th></tr>
<tr><td>Tramas RS-232 válidas recibidas</td><td>54.027, ninguna descartada</td></tr>
<tr><td>Reinicios del módulo</td><td>0</td></tr>
<tr><td>Muestras registradas</td><td>1.440, sensor operativo el 100 % del tiempo</td></tr>
<tr><td>Respuesta HTTP en la red local</td><td>208 ms en el percentil 95</td></tr></table></div>
<p>Durante la prueba hubo dos eventos externos: la balanza se apagó unos 10 segundos (el módulo pasó a «desconectado» y se recuperó solo) y cuatro pedidos quedaron sin respuesta unos 15 segundos por la red local. Los dejo registrados porque explican mejor el comportamiento que un número limpio.</p>
<h2>Un error que me enseñó</h2>
<p>En un momento perdí el código fuente de una versión del firmware (la 2.1.0) que seguía funcionando en el equipo. La reconstruí a partir de lo que estaba grabado en el módulo y seguí desde ahí. Desde entonces guardo un respaldo completo de la memoria del módulo antes de cada cambio.</p>
<h2>Lo que todavía falta</h2>
<ul><li>Es un prototipo validado en banco: todavía no está instalado en un comercio.</li><li>Hay un solo protocolo validado, el de la Kretz Novel.</li><li>No tiene actualización por Wi-Fi: se graba por USB.</li><li>La placa propia, Rev B, está diseñada en KiCad pero no fabricada.</li></ul>
<p>La lección: el camino crítico tiene que ser local, y los diagnósticos tienen que distinguir «no hay dato» de «el hardware falla».</p>
''')

# ── 4 ──────────────────────────────────────────────────────────────────────
nota('de-venta-simple-a-ajolote', '2026-12-23', 'De Venta Simple a Ajolote: tres arquitecturas para un mismo comercio',
     'De una web en Java a un sistema con caja offline, API, panel y app: qué problemas aparecieron al crecer y qué decidí en cada etapa.',
     'Producto', 'n04-portada.webp', 'Caja de Venta Simple y caja de Ajolote lado a lado', AJO, f'''
<p>Ajolote se usa en un autoservicio desde marzo de 2025. Pero el sistema que se usa hoy no es el mismo que se instaló ese día. Esta nota repasa las tres arquitecturas por las que pasó y lo que aprendí en cada salto.</p>
<h2>1. Una web en Java (2024 – julio de 2025)</h2>
<p>La primera versión fue una aplicación web con Java, Spring Boot y MySQL. Sirvió para ordenar productos, precios y ventas, y para que el personal se acostumbrara a cobrar con un sistema. Tenía un límite que en el mostrador se nota enseguida: si se cortaba internet, se cortaba la caja.</p>
<h2>2. Una caja de escritorio con base local (desde agosto de 2025)</h2>
<p>La segunda versión, todavía con el nombre Venta Simple, pasó a Electron con una base de datos local. La caja vendía sin conexión y hablaba con lo que hay en un mostrador real: balanza, ticketera, lector de códigos y cajón de dinero.</p>
<h2>3. Un sistema con varias aplicaciones (desde abril de 2026)</h2>
<p>La versión actual separa responsabilidades: caja de escritorio (Electron y SQLite), API en Python con FastAPI y PostgreSQL, panel web en Next.js y app Android en Flutter. En octubre de 2026 el producto cambió de nombre y pasó a llamarse Ajolote.</p>
{fig('a1-comparacion.webp', 'La caja cuando se llamaba Venta Simple y la caja de Ajolote 1.6.16. Ambas con datos de prueba.')}
<h2>Qué problemas aparecieron al crecer</h2>
<p>Con una sola caja y sin nube, casi todo es fácil. Con dos cajas, un panel y una app aparecen preguntas que antes no existían:</p>
<ul><li><strong>¿Quién manda sobre el stock?</strong> Un conteo del panel viajó como diferencia y el sistema sumó 500 + 200 = 700. La respuesta fue una regla: el precio lo gobierna la nube y el stock, la caja; el stock viaja como operaciones que se aplican una sola vez.</li><li><strong>¿Qué pasa si la factura no sale?</strong> La factura electrónica pasó a una cola con reintentos para no frenar el cobro.</li><li><strong>¿Por qué una factura tarda 7 segundos?</strong> Medí antes de tocar el código: casi la mitad del tiempo se iba en la distancia entre la API y la base de datos.</li></ul>
<h2>Cómo cambió la forma de probar</h2>
<ul><li>más de 1.500 pruebas automatizadas de backend contra PostgreSQL real (1.538 aprobadas en la corrida del 18/11/2026);</li><li>159 versiones de la caja publicadas entre el 15/04 y el 18/11/2026, con actualización automática;</li><li>un laboratorio de certificación con una PC de caja física.</li></ul>
{fig('a1-linea.webp', 'Línea de tiempo del sistema, según el historial de los repositorios.')}
<h2>Lo que cambió en el mostrador</h2>
<p>En el comercio pasamos de necesitar 3 cajeros en horas pico a 2, y a 1 en horarios tranquilos. Es una observación operativa, no una métrica medida por el sistema, pero es la que más me importa. Estimo un volumen habitual de unas 100 ventas diarias, con dos cajas; tampoco es una medición del sistema.</p>
<h2>Lo que todavía no está resuelto</h2>
<ul><li>No hay un entorno de staging separado; el laboratorio cumple ese rol para las versiones candidatas.</li><li>Los despliegues todavía son manuales.</li><li>La API y la base de datos están en regiones distintas.</li></ul>
<h2>Lo que me llevo</h2>
<p>Lo más difícil no fue agregar funciones, sino que lo que ya andaba siguiera andando mientras todo lo demás cambiaba. Cada salto de arquitectura se justificó por un problema que el mostrador ya había mostrado, no por la tecnología en sí.</p>
''')

# ── 5 ──────────────────────────────────────────────────────────────────────
nota('factura-electronica-arca-sin-frenar-el-cobro', '2026-12-30', 'La factura no puede frenar el cobro: integrar ARCA en un punto de venta',
     'Cola fiscal idempotente, reintentos espaciados y una consulta antes de cada reintento para no emitir dos comprobantes por la misma venta.',
     'Integraciones', 'n05-portada.webp', 'Flujo de una factura electrónica desde la caja hasta ARCA', AJO, f'''
<p>En Argentina, un comercio tiene que emitir factura electrónica a través de ARCA. Integrarlo en un punto de venta tiene dos trampas. Si la factura es parte del cobro, una caída del servicio fiscal deja la caja parada. Y si se reintenta mal, se puede emitir un segundo comprobante para la misma venta.</p>
<h2>Separar la venta de la factura</h2>
<p>La decisión de fondo fue que <strong>la venta se cierra en la caja, sin esperar a ARCA</strong>. La factura es un trabajo aparte, que se hace cuando se puede:</p>
<ol><li>La caja registra la venta y la sincroniza con la API.</li><li>La API pone la factura en una cola, con una clave que identifica a esa venta.</li><li>Un proceso intenta emitirla, con esperas crecientes entre intentos: de 30 segundos a 15 minutos.</li><li>Antes de pedir un comprobante nuevo, consulta a ARCA si ya existe uno autorizado para esa venta.</li></ol>
{fig('r02-arca.webp', 'La factura entra en una cola idempotente y se consulta antes de cada reintento.', True)}
<h2>Por qué la consulta antes de reintentar es la parte clave</h2>
<p>El caso peligroso es este: el sistema pide el comprobante, ARCA lo autoriza, pero la respuesta no llega porque se cortó la conexión. Desde afuera parece un error. Si el sistema simplemente reintenta, ARCA autoriza un segundo comprobante para la misma venta.</p>
<p>Por eso, antes de cada reintento, el sistema pregunta qué es lo último que quedó autorizado. Si la venta ya tiene comprobante, lo recupera y termina. Un reintento nunca vuelve a facturar algo que ya se facturó.</p>
<h2>Certificados por comercio</h2>
<p>Cada comercio tiene su propio certificado fiscal. La clave privada se genera en el servidor y se guarda cifrada, con claves que se pueden rotar. Nunca viaja a la caja.</p>
<h2>Cómo lo probé</h2>
<ul><li>Pruebas con PostgreSQL real que cortan el proceso del servidor en plena emisión, para comprobar que al volver no se duplica nada.</li><li>Una prueba específica de dos pedidos simultáneos para la misma venta: tiene que salir un solo comprobante.</li><li>La conciliación del 10/11/2026 contra los registros de ARCA: los comprobantes 1 a 11 salieron completos, sin huecos ni comprobantes de más.</li></ul>
<p>La factura C está en producción desde el 08/11/2026. La caída entre autorizar y guardar la factura tiene pruebas automatizadas aprobadas, pero todavía falta probarla en homologación.</p>
<h2>El costo de esta decisión</h2>
<p>Puede haber facturas emitidas un rato después de la venta. Para el cliente no cambia nada, pero quien lleva la contabilidad tiene que saberlo. Hubo que explicarlo, y conviene hacerlo antes de que pregunten.</p>
<h2>Lo que falta</h2>
<ul><li>Factura A y B: el código las contempla, pero todavía no hay comprobantes de producción porque el comercio emite factura C.</li><li>Unas optimizaciones de rendimiento de la emisión, que preparé y medí en un banco simulado, están en producción desde el 18/11/2026 pero apagadas. Primero quiero medirlas en homologación.</li></ul>
<p>La lección: con un servicio externo, lo que importa no es cuándo responde, sino qué pasa cuando no sabés si respondió.</p>
''')

# ── 6 ──────────────────────────────────────────────────────────────────────
nota('metalsimple-requerimiento-a-software-industrial', '2027-01-06', 'MetalSimple: del requerimiento comercial a una solución de software industrial',
     'Lo que cambia entre un comercio y una compraventa de metales: compras por peso, varias balanzas, stock en kilos y decisiones escritas antes del código.',
     'Software a medida', 'n06-portada.webp', 'Pantalla de nueva compra de MetalSimple con la balanza simulada', MS, f'''
<p>Después de desarrollar un sistema para un autoservicio, me pidieron uno para una compraventa de metales. Pensé que iba a ser una adaptación. No lo fue: casi todo lo que daba por supuesto en un comercio no aplicaba.</p>
<h2>Primero, entender el patio</h2>
<p>Antes de escribir código fui al lugar: cómo se pesa, qué balanzas hay, quién compra, quién vende y qué datos necesita el dueño al cerrar el día. Después armé una propuesta por etapas y recién ahí empecé a desarrollar.</p>
<div class="tabla"><table><tr><th>Comercio</th><th>Compraventa de metales</th></tr>
<tr><td>Vende a clientes</td><td>Sobre todo <strong>compra</strong> por peso a particulares</td></tr>
<tr><td>El precio sale del producto</td><td>El precio depende del material y del kilo</td></tr>
<tr><td>Una balanza de mostrador</td><td>Varias balanzas a la vez</td></tr>
<tr><td>Stock en unidades</td><td>Stock en <strong>kilos</strong> por material, que además se transforma</td></tr>
<tr><td>La caja cobra</td><td>La caja sobre todo paga compras</td></tr></table></div>
{fig('a3-flujo.webp', 'La operación central: una compra por peso.')}
<h2>Decisiones antes del código</h2>
<p>Trabajé con desarrollo guiado por especificación: cada funcionalidad tiene su especificación y cada decisión importante, un registro de decisión de arquitectura. Hoy son 32. Algunas de las que más pesaron:</p>
<ul><li><strong>Escritorio y sin depender de internet.</strong> El patio no puede dejar de comprar porque se cortó la conexión. Electron, React y TypeScript con una base SQLite cifrada; la nube es opcional.</li><li><strong>Plata y peso como enteros.</strong> Centavos y gramos; el neto lo garantiza la base de datos. Lo detallo en una nota propia.</li><li><strong>Cada pesada sabe de qué balanza vino.</strong> Hasta tres balanzas, y el límite lo impone la base.</li><li><strong>Nada se borra.</strong> Las anulaciones son movimientos de compensación, con registro de auditoría.</li><li><strong>Tickets sin módulo nativo.</strong> Los comandos van directo a la cola de impresión de Windows mediante PowerShell, para no recompilar un módulo con cada versión de Electron.</li></ul>
<h2>Las balanzas</h2>
<p>Las balanzas se conectan por puerto serie. Durante el piloto validé la lectura con el indicador del cliente y la impresión con su ticketera. También preparé un transporte por Wi-Fi que reutiliza el módulo con ESP32 que diseñé para Ajolote.</p>
{fig('a3-capturas.webp', 'Capturas de una instalación de demostración, con datos ficticios.')}
<h2>Cómo lo probé</h2>
<ul><li>Pruebas automatizadas e integración continua con lint, tipos, pruebas y una base PostgreSQL de prueba.</li><li>Un instalador para Windows que se prueba solo: 52 de 52 controles con la candidata rc.15 (01/12/2026). La actualización desde rc.14 pasó 20 de 21 controles; el que falta, comprobar el origen del instalador anterior, sigue bloqueado.</li><li>Validación física con los equipos del cliente durante el piloto.</li></ul>
<h2>En qué estado está</h2>
<p class="aviso"><strong>MetalSimple está en piloto con el cliente.</strong> La última versión publicada del escritorio es la candidata 1.0.0-rc.14 (29/11/2026); rc.15 y rc.16 están en prueba, sin publicar. No tiene telemetría de uso, así que no doy métricas de operación: el volumen de 30 a 50 operaciones diarias es una estimación de la actividad del cliente.</p>
<p>La nube de licencias y sincronización está en producción desde el 29/11/2026, y el panel web de la empresa, desde el 01/12/2026, todavía sin empresas reales. Los pedidos web que se confirman desde el escritorio llegan con rc.15, que todavía no está publicada.</p>
<h2>Lo que aprendí</h2>
<p>El rubro manda. Un sistema de gestión no se adapta cambiando nombres: hay que entender cómo circulan la plata y el material. Y las reglas que importan van en la base de datos, no en la buena voluntad del código.</p>
''')

# ── 7 ──────────────────────────────────────────────────────────────────────
nota('una-suite-en-verde-no-alcanza', '2027-01-13', 'Una suite en verde no alcanza: el laboratorio que encontró lo que las pruebas no veían',
     'Más de 1.500 pruebas aprobadas y un error de stock que apareció en una venta manual. Cómo lo investigué, lo corregí y qué cambió en mi forma de validar.',
     'Calidad', 'n07-portada.webp', 'Números de calidad de Ajolote y advertencia sobre el defecto encontrado', AJO, f'''
<p>Ajolote tiene más de 1.500 pruebas automatizadas de backend que corren contra PostgreSQL real (1.538 aprobadas el 18/11/2026), integración continua y 159 versiones de la caja publicadas entre abril y noviembre de 2026. Con todo eso en verde, apareció un error que ninguna prueba había detectado.</p>
<h2>El laboratorio</h2>
<p>Antes de publicar una versión importante armé un laboratorio de certificación aislado: el backend en una copia fija, una base PostgreSQL descartable, pagos simulados, la facturación en el entorno de homologación y una PC de caja física conectada por la red local, con firewall.</p>
<p>La idea era probar como se usa: una persona vendiendo en una caja real, con cortes de red, respuestas que se pierden y dos cajas a la vez.</p>
<h2>El error</h2>
<p>En una venta manual de 2 unidades, con una caja asignada a una sucursal, el stock de la nube quedó en <strong>−2</strong> cuando tenía que quedar en 48.</p>
<p>La causa: cuando un producto todavía no tenía filas de stock por sucursal, el código creaba la fila de la sucursal con 0 y después recalculaba el total como la suma de las filas. El stock que estaba registrado solo a nivel general desaparecía del cálculo.</p>
{fig('p10-pruebas.webp', 'Las pruebas automáticas miden lo que les pediste que midan.', True)}
<h2>Qué hice, en orden</h2>
<ol><li><strong>Medir el impacto antes de tocar nada.</strong> Revisé producción con una transacción de solo lectura: ningún producto ni movimiento afectado.</li><li><strong>Reproducir.</strong> Escribí 6 pruebas que fallan con el código anterior.</li><li><strong>Corregir.</strong> El producto se bloquea durante la operación y el stock existente se registra como fila general antes de sumar la sucursal.</li><li><strong>Ampliar el verificador de integridad.</strong> Y ahí apareció otra sorpresa.</li></ol>
<h2>El verificador que no verificaba</h2>
<p>Al ampliar el verificador de integridad descubrí que, con un cambio de versión de la librería de base de datos, algunos controles quedaban como «no evaluado»… y la base parecía íntegra. Un control que no puede evaluar no puede dar el visto bueno. Ahora, si un control no se puede evaluar, la verificación falla.</p>
<h2>Resultados</h2>
<ul><li>28 de 28 pruebas de inventario y la suite completa en verde con la corrección.</li><li>La venta manual repetida en el laboratorio (VTA-003), con coincidencia total entre PostgreSQL y la base local de la caja.</li><li>La corrección está validada en el laboratorio desde el 20/11/2026, pero todavía no está publicada: espera la certificación de la versión.</li></ul>
<h2>Qué cambió en mi forma de validar</h2>
{fig('p11-validacion.webp', 'Los pasos que sigue una versión antes de llegar a la caja.', True)}
<p>Las pruebas automáticas siguen siendo la base: corren en cada cambio y atrapan las regresiones. Pero miden lo que yo pensé que podía fallar. El laboratorio encuentra lo que no pensé: una sucursal sin filas, una caja que pierde su configuración, un reintento que llega tarde. Al 29/11/2026, el laboratorio tenía 12 pruebas de operación aprobadas con evidencia, además de 13 pasos de preparación, y encontró más defectos de este tipo.</p>
<p>La lección: una suite en verde es una condición necesaria, no una prueba de que el sistema anda.</p>
''')

# ── 8 ──────────────────────────────────────────────────────────────────────
nota('nunca-un-float-para-la-plata', '2027-01-20', 'Nunca un float para la plata ni para el peso: decisiones de datos en MetalSimple',
     'Centavos y gramos como enteros, el neto garantizado por la base, un límite de balanzas que impone un trigger y licencias que resisten un reloj mal configurado.',
     'Arquitectura', 'n08-portada.webp', 'Decisión de arquitectura: dinero y peso como enteros', MS, f'''
<p>En un sistema que compra metal por kilo, el tipo de dato del peso y de la plata no es un detalle. Esta nota junta cuatro decisiones de MetalSimple que tienen algo en común: ponen las reglas importantes donde no se pueden saltear.</p>
<h2>1. Plata en centavos, peso en gramos</h2>
<p>En la mayoría de los lenguajes, <code>0,1 + 0,2</code> no da exactamente <code>0,3</code> con números de punto flotante. En una compra, ese error chiquito se multiplica por kilos y por cientos de operaciones, y aparece justo cuando el arqueo no cierra.</p>
<p>La decisión quedó escrita antes de programar: los montos se guardan en centavos como enteros y los cálculos se hacen con enteros grandes; los pesos se guardan en gramos, también enteros. Nunca decimales de punto flotante ni texto con decimales.</p>
{fig('p09-adr.webp', 'La decisión, tal como quedó registrada.', True)}
<h2>2. El neto lo garantiza la base</h2>
<p>El neto de una compra es bruto menos tara. Lo calcula el programa, pero no confío solo en eso. La tabla de compras tiene una restricción:</p>
<pre><code>CHECK (net_weight_g = gross_weight_g - tare_weight_g)</code></pre>
<p>Si algún día un error intenta guardar un neto incorrecto, la base lo rechaza. El error aparece en el momento, no en el arqueo de fin de mes.</p>
<h2>3. Un límite que no depende de la buena conducta</h2>
<p>El acopio usa varias balanzas a la vez. El sistema admite hasta tres, cada una con un identificador estable, y cada pesada queda registrada con la balanza que la produjo. El tope de tres no lo controla solo la pantalla: lo impone un trigger en la base. Cualquier camino que intente agregar una cuarta falla.</p>
<h2>4. Licencias que resisten el reloj de Windows</h2>
<p>Un caso menos obvio: si alguien adelanta el reloj de la PC a 2030, una licencia mal diseñada puede guardar esa fecha como «la más reciente que vi» y quedar vencida para siempre, aunque después se corrija el reloj. Lo llamé «envenenamiento hacia adelante».</p>
<p>La solución fue separar tres marcas de tiempo con autoridad distinta, para que un salto del reloj en cualquier dirección no deje el sistema bloqueado ni permita extender una licencia.</p>
<h2>Y nada se borra</h2>
<p>Las compras y ventas no se eliminan: se anulan con un movimiento de compensación, y el registro de auditoría tiene controles de integridad. Si algo se corrige, se ve qué, quién y cuándo.</p>
{fig('r05-adr.webp', 'Algunos de los 32 registros de decisión del proyecto.', True)}
<h2>Por qué escribir la decisión primero</h2>
<p>Estas cuatro decisiones están documentadas como registros de decisión de arquitectura, con contexto, alternativas descartadas y consecuencias. Escribirlas me obligó a pensar alternativas antes de comprometerme, y hoy me permiten explicar el sistema a cualquiera.</p>
<p>MetalSimple está en piloto con el cliente. Las decisiones de datos, en cambio, ya no se discuten: están en la base.</p>
''')

# ── 9 ──────────────────────────────────────────────────────────────────────
nota('incidente-6-minutos-sin-api-postmortem', '2027-01-27', 'Seis minutos sin API: el postmortem de un incidente de producción',
     'Un despliegue dejó la API respondiendo 502 durante el arranque. Recuperación, causas encadenadas y los controles que agregué para que no se repita.',
     'Operación', 'n09-portada.webp', 'Línea de tiempo del incidente y las medidas de prevención', AJO, f'''
<p>El 3 de noviembre de 2026, un despliegue dejó la API de Ajolote sin responder durante el arranque. La plataforma devolvía error 502. Esta nota es el postmortem: qué pasó, cómo lo resolví y qué cambié.</p>
<h2>Primero, restaurar</h2>
<p>Intenté volver a la versión anterior desde la API de la plataforma de hosting y el pedido fue rechazado. Entonces volví a publicar la versión anterior desde mi copia local. La API respondió de nuevo en unos 6 minutos.</p>
<p>Las cajas del comercio trabajan contra su base local, así que no dependen de la API para cobrar. Esa decisión de arquitectura hizo que el incidente fuera grave para el backend, pero no para el mostrador.</p>
{fig('p05-incidente.webp', 'El incidente, de los síntomas a la prevención.', True)}
<h2>Después, entender</h2>
<p>No hubo una sola causa. Hubo tres que se sumaron:</p>
<ol><li><strong>El chequeo de salud no estaba aplicado.</strong> La configuración existía en el repositorio, pero la plataforma la ignoraba. Nadie esperaba a que la versión nueva estuviera lista antes de mandarle tráfico.</li><li><strong>El arranque hacía demasiado.</strong> La API ejecutaba unas 200 sentencias de cambio de esquema en serie al iniciar, y la base estaba en otra región: cada una pagaba la latencia.</li><li><strong>Esas sentencias tomaban bloqueos exclusivos.</strong> Mientras corrían, nada más podía usar esas tablas.</li></ol>
<h2>Lo que cambié</h2>
<ul><li><strong>Huella de esquema:</strong> si el esquema no cambió desde el último arranque, la fase de cambios se saltea.</li><li><strong>Chequeo de salud aplicado de verdad,</strong> más una prueba rápida y un monitoreo después de cada despliegue.</li><li><strong>Respaldo cifrado y huellas de datos</strong> antes y después de cada despliegue, para poder comparar.</li><li><strong>Certificación por SHA:</strong> solo se despliega una versión cuyas pruebas pasaron en la integración continua sobre ese mismo commit. Esta regla llegó después de que dos pruebas en rojo terminaran en producción por publicar una copia que no había pasado por la integración continua.</li></ul>
<h2>Por qué escribí el postmortem</h2>
<p>Trabajo solo en este producto, así que no había nadie a quien explicarle nada. Lo escribí igual, con un runbook de qué hacer si vuelve a pasar, porque en el próximo incidente no quiero depender de mi memoria. Escribirlo también me mostró que dos de las tres causas eran decisiones mías que había dado por buenas sin probarlas.</p>
<h2>Lo que sigue pendiente</h2>
<ul><li>Los despliegues todavía son manuales, desde mi PC.</li><li>No hay un entorno de staging separado.</li><li>La API y la base de datos siguen en regiones distintas.</li></ul>
<p>La lección: un incidente casi nunca tiene una causa. Tiene una cadena, y conviene cortarla en más de un eslabón.</p>
''')

# ── 10 ─────────────────────────────────────────────────────────────────────
nota('por-que-una-factura-tardaba-7-segundos', '2027-02-03', 'Medir antes de optimizar: por qué una factura tardaba 7 segundos',
     'La intuición decía «el código es lento». Las mediciones mostraron otra cosa: 30 consultas cruzando continentes. Qué cambié y qué todavía no activé.',
     'Rendimiento', 'n10-portada.webp', 'Barras con el tiempo de una factura antes y después en el banco simulado', AJO, f'''
<p>En noviembre de 2026, emitir una factura desde la caja de Ajolote tardaba alrededor de 7,4 segundos. Para un cliente que espera el ticket, es mucho. Mi primera reacción fue buscar qué parte del código era lenta. Me equivoqué de lugar.</p>
<h2>Medir primero</h2>
<p>Antes de optimizar, medí la emisión de punta a punta, desde el clic en la caja, y conté cuántas consultas a la base hacía una factura. Una prueba automática quedó fijando ese conteo, para que una mejora futura no lo empeore sin que me entere.</p>
<p>El resultado: el código no era el problema principal. La API estaba en una región de Estados Unidos y la base de datos, en una región de Brasil. Cada consulta pagaba unos 117 milisegundos de ida y vuelta, y una factura hacía unas 30.</p>
<div class="tabla"><table><tr><th>Componente</th><th>Aproximado</th></tr>
<tr><td>Latencia por consulta entre regiones</td><td>~117 ms</td></tr>
<tr><td>Consultas por factura</td><td>~30</td></tr>
<tr><td>Solo en latencia de red</td><td>~3,5 s</td></tr></table></div>
<p>Casi la mitad del tiempo se iba en viajes entre continentes.</p>
<h2>Qué cambié</h2>
<ul><li><strong>Un bloqueo compartido</strong> en la base para coordinar las emisiones.</li><li><strong>Conexiones persistentes con el servicio fiscal,</strong> en lugar de abrir una nueva para cada comprobante, con cierre de las conexiones ociosas a los 30 segundos.</li><li><strong>Un reintento acotado</strong> si se corta una conexión reutilizada.</li></ul>
<p>En un banco simulado, el tiempo bajó de 7,39 a 6,09 segundos.</p>
<h2>Por qué todavía no está activado</h2>
<p class="aviso">Los cambios están en producción desde el 18/11/2026, pero detrás de variables de configuración apagadas. No los voy a encender sin medirlos antes contra el entorno de homologación de ARCA.</p>
<p>Un banco simulado no tiene la latencia ni los límites del servicio real. Si encendiera las optimizaciones directamente, no sabría si una mejora o un problema vienen de mi cambio o del entorno.</p>
<h2>La solución de fondo</h2>
<p>La mejora más grande no está en el código: es poner la API y la base de datos en la misma región. Es una decisión de infraestructura con su propio riesgo (migrar una base en producción) y la estoy evaluando aparte.</p>
<h2>Lo que me llevo</h2>
<ul><li><strong>La intuición apunta al código; las mediciones apuntan adonde está el problema.</strong></li><li><strong>Fijar lo medido con una prueba</strong> evita retrocesos silenciosos.</li><li><strong>Una optimización detrás de una variable</strong> se puede activar, medir y desactivar sin desplegar de nuevo.</li></ul>
''')

# ── 11 ─────────────────────────────────────────────────────────────────────
nota('fuga-de-memoria-en-una-experiencia-3d', '2027-02-10', 'La memoria crecía con cada libro que se abría: una fuga en una experiencia 3D',
     'Cómo reproduje, diagnostiqué y corregí una fuga de memoria con three.js y GSAP: −66,7 % de memoria y −49,7 % de CPU en reposo, medidos en un banco automatizado.',
     'Rendimiento web', 'n11-portada.webp', 'Memoria JavaScript antes y después de la corrección', [('Caso La Hora Inquieta', 'hora-inquieta.html')], f'''
<p>La Hora Inquieta es una plataforma narrativa que desarrollé: una biblioteca en 3D que se recorre en el navegador, libros que se leen como escenas y una tienda de ediciones digitales. En octubre de 2026 encontré tres problemas: la memoria crecía cada vez que se abría y cerraba un libro, la biblioteca seguía trabajando aunque nadie la tocara y la imagen daba tirones al girar.</p>
<h2>Reproducir antes de corregir</h2>
<p>Armé un banco automatizado que hace el recorrido biblioteca → libro → biblioteca <strong>50 veces</strong>, sin recargar y alternando dos títulos. Después de cada vuelta fuerza la recolección de basura y registra memoria JavaScript, nodos, listeners y contextos WebGL vivos. Además tomé capturas del heap en las vueltas 0, 10, 30 y 50.</p>
<p class="aviso">Condiciones: Chrome con GPU real en una PC (GTX 1650), emulando la pantalla de un Pixel 7. No es un teléfono físico; esa prueba está pendiente. Las mediciones son del informe del 21/10/2026.</p>
<h2>Qué encontré</h2>
<p>La memoria crecía 1,57 MB por vuelta y, después de 50 vueltas, había <strong>51 contextos WebGL vivos</strong> cuando debería haber uno. Las causas:</p>
<ol><li><strong>Renderizadores retenidos por cachés.</strong> three.js asocia a cada textura, material y geometría un listener que apunta al renderizador que la dibujó. Esos recursos estaban en caché y nunca se liberaban, así que cada visita dejaba un renderizador entero retenido.</li><li><strong>Animaciones pausadas que no morían.</strong> Algunos tweens de GSAP quedaban en la línea de tiempo global y retenían el árbol de la biblioteca desmontada.</li><li><strong>Un listener nuevo en cada montaje,</strong> por <code>gsap.matchMedia</code>.</li></ol>
<h2>Qué cambié</h2>
<p>Vaciar todas las cachés habría resuelto la memoria pero empeorado la experiencia: cada libro habría tenido que volver a decodificar sus imágenes. La corrección fue más precisa: al desmontar, quitar exactamente los listeners que había colgado ese renderizador; matar los tweens en la limpieza; y consultar la preferencia de movimiento al montar, sin dejar listeners permanentes.</p>
{fig('a4-memoria.webp', 'Memoria tras 50 recorridos: 118,3 MB antes y 39,4 MB después.')}
<div class="tabla"><table><tr><th>Vuelta 50</th><th>Antes</th><th>Después</th></tr>
<tr><td>Memoria JavaScript</td><td>118,3 MB</td><td>39,4 MB</td></tr><tr><td>Nodos</td><td>26.198</td><td>797</td></tr>
<tr><td>Listeners</td><td>1.564</td><td>413</td></tr><tr><td>Contextos WebGL vivos</td><td>51</td><td>1</td></tr>
<tr><td>Crecimiento por vuelta</td><td>+1,57 MB</td><td>−0,004 MB</td></tr></table></div>
<h2>Trabajar sin que nadie mire</h2>
<p>Agregué perfiles de calidad que bajan solos si el equipo no sostiene el ritmo, dejé de actualizar lo que no se ve y, en celulares, limité el dibujo a 30 cuadros por segundo en reposo y 60 al tocar. Con la biblioteca en reposo 10 minutos y la CPU frenada 4 veces, el tiempo de CPU bajó de 35,6 a 17,9 segundos por minuto.</p>
{fig('a4-cpu.webp', 'CPU en reposo: −49,7 %.')}
<p>Los tirones al girar venían de compilar cada material la primera vez que entraba en cuadro. Ahora se compilan al arrancar. Está implementado, pero no lo medí en banco, así que no doy una cifra.</p>
<h2>Lo que aprendí</h2>
<ul><li>Un problema de memoria se resuelve con un banco, no con intuición.</li><li>Contar contextos WebGL dijo más que mirar megabytes.</li><li>Liberar no es vaciar.</li></ul>
<p>Investigué, decidí y validé estos cambios; la implementación la hice con desarrollo asistido por IA.</p>
''')

# ── 12 ─────────────────────────────────────────────────────────────────────
nota('validar-pagos-sin-duplicar-un-cobro', '2027-02-17', 'Cómo validar un sistema de pagos cuando no podés duplicar un cobro',
     'En un punto de venta, la pregunta clave no es «¿se cobró?» sino «¿quién confirmó que se cobró?». Las reglas que usa Ajolote con Mercado Pago, pagos mixtos y reintentos.',
     'Integraciones', 'n12-portada.webp', 'Pantalla de cobro de la app Ajolote con los medios de pago', AJO, f'''
<p>En una caja, cobrar dos veces es peor que no cobrar. Y un cobro aprobado sin venta registrada es un problema contable y de confianza. Cuando integré Mercado Pago y los pagos mixtos en Ajolote, tuve que decidir quién confirma cada cosa.</p>
<h2>Regla 1: lo que dice la pantalla no es una confirmación</h2>
<p>La pantalla de la caja puede decir que un QR se pagó, pero eso no alcanza. El cobro previo (QR, terminal o transferencia) lo verifica el proceso principal de la aplicación, consultando a Mercado Pago. Solo lo que se confirmó contra el proveedor cuenta como pago verificado, y solo eso se muestra en el ticket como cobro confirmado.</p>
<h2>Regla 2: el pago aprobado se guarda antes que la venta</h2>
<p>Si el pago está aprobado y después falla el registro de la venta (la base está ocupada o se cortó la luz), el sistema tiene que saber que existe un cobro sin venta. Por eso el pago aprobado se guarda primero. Si la venta falla, el mensaje al cajero lo dice claro: el pago quedó registrado como cobro aprobado sin venta y, al reintentar, no se cobra de nuevo.</p>
{fig('r03-pagos.webp', 'Cobro en la app Ajolote: confirmado por el proveedor o declarado por el cajero.', True)}
<h2>Regla 3: en un pago mixto, cada parte es una declaración</h2>
<p>Un cliente paga una parte en efectivo y otra con QR. En un pago mixto, cada parte la asigna el cajero: no hay una terminal que confirme cada una. Si alguna parte es QR o transferencia y no hay un pago verificado detrás, la venta se registra, pero queda <strong>marcada para revisar en el cierre de caja</strong>. El arqueo separa lo confirmado por Mercado Pago de lo declarado.</p>
<h2>Regla 4: un pedido repetido devuelve la venta que ya existe</h2>
<p>Un doble clic o un reintento después de un corte pueden mandar el mismo cobro dos veces. Cada pedido lleva un identificador de solicitud: si llega de nuevo, el sistema devuelve la venta existente y no verifica ni cobra nada otra vez.</p>
<h2>Regla 5: cada caja ve solo sus intenciones de cobro</h2>
<p>La referencia de un cobro con QR queda atada a la intención generada por esa caja. Una caja no puede «adoptar» un pago iniciado en otra.</p>
<h2>Cómo lo pruebo</h2>
<ul><li>Pruebas automatizadas de cobro previo, cobro verificado, pagos mixtos y venta idempotente, que corren en cada cambio.</li><li>Un simulador de Mercado Pago en el laboratorio, para probar aprobaciones, rechazos y respuestas que se pierden sin tocar dinero real.</li><li>Casos manuales de cierre de caja con pagos verificados y declarados.</li></ul>
<h2>En qué versión está</h2>
<p>Estas cinco reglas están en la versión publicada de la caja (1.6.15, del 15/11/2026). El cobro con terminal Point se consulta por la API de Orders de Mercado Pago desde el 11/11/2026; el QR, por la referencia de la intención de cobro que generó la caja.</p>
<p>La lección: en pagos no alcanza con saber si algo se cobró. Hay que saber quién lo confirmó, y que el sistema nunca trate una declaración como si fuera una confirmación.</p>
''')

(SRC / 'notas.json').write_text(json.dumps(NOTAS, ensure_ascii=False, indent=2), encoding='utf-8')
for n in NOTAS:
    print(n['fecha'], n['lectura'], 'min', n['slug'])
