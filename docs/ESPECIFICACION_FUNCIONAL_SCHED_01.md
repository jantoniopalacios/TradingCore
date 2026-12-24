# TradingCore — Especificación funcional del Scheduler básico (SCHED-01)

**Fecha:** 24/12/2026
**Estado:** requisitos de los siete bloques y orden de implementación aprobados. Sin cambios de código ni autorización de activación.
**Destino propuesto:** `docs/ESPECIFICACION_FUNCIONAL_SCHED_01.md`.

## 0. Objetivo, alcance y referencias

Utilizar TradingCore diariamente para detectar oportunidades, cambios de señales y niveles de protección, con una ejecución fiable, un correo operativo y resultados consultables en BacktestWeb. Se trata de análisis simulado por activo, no de gestión de una cartera real ni de envío de órdenes.

Reutilizar APScheduler, la configuración por usuario, el motor común, los mecanismos de descarga y caché, PostgreSQL, HIST-01, la pestaña Scheduler y el transporte de correo existente. No rediseñar los componentes que funcionan. Los fundamentales no son prioritarios; la actualización independiente se aplaza a FUND-07. El cálculo incremental, la operativa real y la ampliación intradiaria quedan fuera de la primera entrega.

Referencias: PROJECT_HANDOFF.md, ROADMAP.md, ARCHITECTURE.md y ZIP TradingCore_756ac58.zip. Estado comunicado por el responsable al inicio: ENVY/GitHub en `a01ffd6` (main); TradingCorePro en `756ac58`, BacktestWeb y PostgreSQL operativos, Scheduler deshabilitado, stashes y lanzadores preservados; HIST-01 cerrado; incidencia Pygments resuelta y publicación documental validada; mantenimiento de Node.js pendiente. El ZIP corresponde a `756ac58`; no se ha verificado todavía que el código funcional de la copia coincida con el repositorio real de ENVY. Referencia anterior de pruebas: ENVY 684 superadas y 18 advertencias; TradingCorePro 683 superadas, una omitida justificadamente y 18 advertencias.

El ROADMAP histórico asigna a SCHED-01 el diagnóstico, SCHED-02 la ejecución controlada y recuperación y SCHED-03 notificación y programación fiables. Los requisitos de esta especificación abarcan esos tres ámbitos para alcanzar una primera utilización operativa; no se eliminan ni se cambian el significado de los identificadores existentes.

## 1. Activación y usuarios

- Activar Scheduler y enviar correo son dos preferencias independientes, por usuario.
- La ejecución usa los activos y parámetros propios del usuario. La configuración de un usuario no modifica la de los demás.
- Si Scheduler está activo y correo desactivado, ejecutar y guardar el historial sin enviar notificaciones.
- Si Scheduler está desactivado y correo activado, no programar ese usuario; conservar el comportamiento de correo de un backtest manual cuando proceda.
- El destinatario o destinatarios se configuran independientemente. Verificar los destinatarios autorizados antes de enviar correo real.
- BacktestWeb permite configurar y monitorizar; arranque y parada general del proceso desde Windows.

**Criterio de aceptación:** probar las combinaciones de las dos preferencias y el aislamiento multiusuario sin enviar correo real.

## 2. Programación y recuperación temporal

Horarios comunes, zona `Europe/Madrid`:

| Temporalidad | Programación acordada |
|---|---|
| Diaria (1d) | Lunes a viernes, 23:00. |
| Semanal (1wk) | Viernes, 23:00. |
| Mensual (1mo) | Después del cierre de la última sesión del mes. |
| Intradiaria | Conservar el mecanismo existente; revisión específica posterior. |

- Analizar exclusivamente velas cerradas. La hora programada no prueba que una vela esté cerrada, disponible o completa.
- Distinguir mercados abiertos, festivos bursátiles y cotizaciones no actualizadas. Tener en cuenta que los activos pueden pertenecer a distintos mercados; un festivo no equivale a una descarga fallida.
- Recuperar únicamente la última ejecución pendiente relevante por usuario y temporalidad tras una interrupción; no ejecutar retrospectivamente todas las sesiones perdidas.
- Mantener la programación habitual tras la recuperación y evitar duplicar ejecuciones ya registradas.
- Primera entrega operativa centrada en 1d; conservar el soporte existente de otras temporalidades y validar específicamente semanal/mensual antes de declararlas operativas. No introducir horarios personalizados en este incremento.

**Criterio de aceptación:** pruebas con reloj controlado, festivos, cambios de zona horaria, reinicio y ejecución ya completada; ninguna vela en formación genera una novedad.

## 3. Datos de mercado y fundamentales

- Reutilizar la descarga y caché OHLCV; verificar la fecha efectiva de última vela, no exclusivamente la fecha de modificación del archivo. Descargar cuando sea necesario, reutilizar datos válidos entre usuarios y proteger frente a descargas truncadas o degradadas.
- No repetir descargas de históricos si ya existe información válida. No introducir un rediseño general DATOS-01.
- Clasificar cada activo:

| Estado | Actuación |
|---|---|
| Actualizado | Procesar normalmente. |
| Mercado cerrado | Utilizar la última sesión válida; no presentar el estado anterior como una señal nueva. |
| Desactualizado | Intentar actualizar; si persiste, indicar la incidencia y no presentar nuevas oportunidades para ese activo. |
| Sin datos válidos | Omitir el activo e informar del motivo. |

- Un fallo individual no impide analizar los demás activos.
- Reutilizar las reglas actuales de fundamentales y su política de actualización; evitar descargas redundantes, respetar filtros, suficiencia y disponibilidad temporal, sin alterar los criterios del usuario ni introducir look-ahead bias. Identificar limitaciones cuando proceda. Una estrategia puramente técnica no debe depender innecesariamente de fundamentales.
- No adelantar FUND-02 ni FUND-07 salvo que una garantía imprescindible del incremento lo requiera.

Registrar número de activos solicitados, procesados, sin nueva vela por cierre, desactualizados y omitidos (motivo), así como incidencias fundamentales cuando correspondan.

**Criterio de aceptación:** simular cierres, caché del mismo día con vela antigua, descarga fallida, datos incompletos y ausencia de fundamentales; no presentar señales no acreditadas como nuevas.

## 4. Ejecución y detección de novedades

- Utilizar la última configuración guardada al iniciar cada ejecución: activos, temporalidad, fecha inicial, capital y comisión, indicadores, roles de señal y filtro, Stop Loss, filtros fundamentales activados y modelo Close/Open o Close/Close.
- Mantener la fecha de inicio establecida y adaptar automáticamente la fecha final a la última vela cerrada disponible. No usar la fecha histórica de fin de un backtest manual como límite permanente del Scheduler.
- Mantener el backtest completo y el motor compartido. No crear un motor incremental ni duplicar cálculos.
- Comparar con la última ejecución automática válida del mismo usuario, no con la última tanda manual.
- Identificar las novedades: señales de compra/venta, ejecuciones simuladas, cambios de stop, posiciones abiertas sin cambios y activos fuera sin señales nuevas.
- Detectar cambios de estrategia, activos, fecha de inicio y parámetros relevantes. No presentar diferencias producidas por reconfiguración o recálculo histórico como señales nuevas.
- La primera ejecución establece una referencia inicial: estado de los activos, posiciones abiertas, stops vigentes y señales pendientes de la última vela. No anunciar todas las operaciones históricas.
- Conservar el significado de MOTOR-01: señal != ejecución simulada != operación real. Mantener fecha de señal, fecha de ejecución, stops y estado final acreditados.

**Criterio de aceptación:** primera ejecución, ejecución sin cambios, compra/venta pendiente, compra/venta simulada, cambio de SL, modificación de configuración y tanda manual intercalada; no repetir señales antiguas ni atribuir al mercado un cambio de configuración.

## 5. Informe por correo

Enviar un informe después de cada ejecución diaria, aunque no existan novedades, si está habilitado el correo. Para otros intervalos, el informe corresponde a su ejecución programada. Formato HTML legible en ordenador y móvil. El objetivo es seguimiento operativo, no un informe exhaustivo de backtesting.

### Estructura acordada

1. **Asunto y cabecera:** TradingCore, fecha del informe, usuario, temporalidad, modelo de ejecución. Identificar si es referencia inicial, recuperación o cambio de configuración.
2. **Resumen:** activos analizados/solicitados, nuevas señales de compra y venta, operaciones simuladas y cambios de SL relevantes; número de posiciones abiertas y activos fuera sin novedades. Indicar expresamente si no hay novedades.
3. **Nuevas oportunidades de compra y señales de venta:** símbolo, nombre de empresa, fecha de señal, último cierre, indicadores o condiciones responsables cuando estén acreditados, estado de ejecución (pendiente/simulada), SL inicial si está calculado. Si concurren varios motivos acreditados, identificarlos.
4. **Cambios de Stop Loss:** activo, SL anterior y nuevo, variación, distancia entre cierre y nuevo SL, motivo acreditado. Incluir subidas y bajadas permitidas por la estrategia.
5. **Posiciones simuladas abiertas:** activo, fecha y precio de entrada, último cierre, rentabilidad desde entrada, SL vigente, distancia porcentual al SL, fecha de última modificación del SL.
6. **Incidencias y calidad:** activos desactualizados u omitidos, última fecha disponible y motivo, festivos, problemas de descarga o fundamentales cuando proceda. Diferenciar resultado completo y parcial.
7. **Pie de ejecución:** hora, duración, persistencia de resultados y referencia a la tanda/historial. Recordatorio explícito: señales, posiciones y operaciones simuladas; no son confirmaciones del bróker.

Los activos fuera sin novedades se resumen mediante un recuento; el detalle está en BacktestWeb. No incluir de entrada rentabilidad histórica completa, Sharpe, Sortino, Profit Factor, operaciones históricas completas, gráficos, configuración íntegra, fundamentales detallados ni ranking por rentabilidad histórica.

**Criterio de aceptación:** comparar el HTML generado con datos sintéticos conocidos; comprobar eventos, fechas, niveles, estados, incidencias, legibilidad móvil y ausencia de novedades. El transporte será simulado hasta contar con autorización expresa.

## 6. Historial, trazabilidad y monitorización

- Reutilizar la persistencia SQL de HIST-01 para resultados, configuración efectiva, métricas, diario, posiciones, señales, stops y datos necesarios para consultar gráficos. No crear un historial de backtests independiente.
- Identificar origen de tanda: manual, automático o automático recuperado. Añadir un indicador discreto al historial sin rediseñar sus vistas.
- Separar la retención manual y automática. Manual: política existente. Automática: últimas 10 tandas por usuario como valor inicial configurable. Requiere autorización explícita de borrado independiente; sin autorización, conservar todas. Las tandas automáticas no deben desplazar las manuales ni viceversa; proteger la última referencia automática válida mientras sea necesaria.
- Tandas antiguas: no reconstruir su origen ni reasignarlas sin evidencia; conservarlas.
- Mantener la pestaña Scheduler y ampliar solo lo necesario para distinguir jobs previstos y activos, proceso, próxima ejecución, última ejecución, duración, incidencias, estado del cálculo/SQL y estado independiente del correo.
- Registrar usuario, hora prevista y real, fecha/periodo analizado, duración, configuración efectiva, tanda SQL, activos procesados/omitidos, resultado, estado de correo e incidencias.
- Mantener permisos: administrador monitoriza globalmente; usuarios configuran y consultan solo sus datos. Administración del proceso desde Windows sin nuevos botones de arranque/parada en web.

**Criterio de aceptación:** una tanda automática y una manual del mismo usuario se identifican y conservan correctamente con políticas independientes, sin borrar datos cuando no existe autorización y sin acceder a resultados ajenos.

## 7. Incidencias, recuperación y duplicidades

### Tratamiento y reintentos

| Incidencia | Actuación |
|---|---|
| Descarga de un activo | Reintentar si es transitoria y continuar con los demás si persiste. |
| Cotización desactualizada | No generar novedades para el activo; informar. |
| Fundamentales insuficientes | Respetar los filtros configurados e informar. |
| Error de usuario/configuración | Registrar y continuar con otros usuarios; no reintentar configuraciones inválidas. |
| PostgreSQL inaccesible | Aplazar y reintentar. |
| Persistencia SQL fallida | No declarar éxito, ni notificar resultados como guardados. |
| Correo fallido | Conservar cálculo y tanda; reintentar solo correo cuando sea seguro. |
| Interrupción del proceso | Recuperar solo última ejecución pendiente relevante y restablecer programación. |

Dos reintentos adicionales para fallos potencialmente transitorios: primero tras 5 minutos, segundo tras otros 15 minutos (20 minutos desde el fallo inicial si no hay demoras adicionales). Si persiste, registrar y continuar; no bloquear indefinidamente a otros usuarios.

Distinguir ejecución completa, parcial y fallida; persistencia SQL y estado de correo independiente (desactivado, pendiente, enviado, fallido, incierto). Conservar el informe generado y su estado de envío para recuperarlo tras reinicio. Si SMTP pudo aceptar un mensaje pero se perdió la confirmación, no reenviar a ciegas: conservar la incertidumbre para revisión. Confirmación SMTP implica aceptación por el servidor, no lectura ni entrega garantizada en bandeja de entrada.

### Protección frente a duplicados y concurrencia

- Identidad inequívoca de la ejecución: usuario, temporalidad, periodo de mercado y configuración efectiva.
- Impedir dos procesos Scheduler simultáneos en un servidor, incluido el modo inmediato cuando se solape.
- Evitar segundas tandas automáticas equivalentes al recuperar ejecuciones y reenvíos de correo ya aceptados.
- Conservar la ejecución secuencial existente y reutilizar las transacciones y bloqueos disponibles. Proteger específicamente recursos compartidos con BacktestWeb (SQL, datos y cachés); no impedir el uso normal de la web durante todo el funcionamiento del Scheduler.
- Tras reinicio, recuperar configuración, identificar último ciclo y pendiente relevante, verificar persistencia previa, recuperar envíos pendientes seguros y restablecer programación.
- Incidencias individuales en el correo; problemas generales en logs y monitorización, evitando avisos repetitivos. Otros canales administrativos quedan aplazados.

**Criterio de aceptación:** comprobar fallo parcial y total, error SQL, SMTP rechazado e incierto, reintentos controlados, reinicio antes/después de guardar y concurrencia de Scheduler/backtest manual. No duplicar tandas ni reejecutar cálculo únicamente por un fallo de correo.

## 8. Orden de implementación aprobado

La numeración de los siguientes incrementos está aprobada y subordinada a los identificadores vigentes del ROADMAP. No representa funcionalidades ya implementadas ni autorización de despliegue.

| Incremento | Trabajo | Verificación de salida |
|---|---|---|
| SCHED-01.1 — Diagnóstico y línea base (solo lectura) | Contrastar ENVY con ZIP; revisar Git, dos stashes (rutas Scheduler), tareas Windows, PID/estado, lanzadores, permisos, configuración, dependencias, destinatarios sin revelar credenciales. | Estado real y suite base registrados; inventario de mecanismos reutilizables; ningún proceso ni correo activado. |
| SCHED-02.A — Activación y ejecución controlada | Separar preferencias por usuario, conservar configuración efectiva, origen de tanda, identidad y estados persistentes; definir protección contra concurrencia, transacciones y retención separada. | Pruebas de combinaciones, aislamiento, duplicados, historial y retención sin borrados no autorizados. |
| SCHED-02.B — Datos cerrados y ejecución diaria | Fecha final dinámica, validación de velas/caché, tratamiento de festivos y datos obsoletos; continuar con otros activos. Backtest completo con persistencia existente. | Pruebas sintéticas de fechas, caché, parciales y errores, sin proveedores reales. |
| SCHED-02.C — Comparación y recuperación | Referencia inicial y comparación con tanda automática anterior, cambios de configuración, novedades, estados y recuperación/reintentos seguros. | Casos conocidos de señales, SL, reinicio y ejecución equivalente; preservación de referencia. |
| SCHED-03.A — Informe y transporte | Generar correo HTML a partir de resultados acreditados; persistir informe/estado de envío, probar reintentos y casos SMTP inciertos. | Informe diario con/sin cambios, pruebas de transporte simulado, sin backtest duplicado por correo. |
| SCHED-03.B — Programación y monitorización | Ajustar horarios acordados y recuperación, actualizar la pestaña existente, diferenciar trabajos previstos y reales, validar ciclo diario y reglas de otras temporalidades. | Reloj/calendario simulado, permisos, monitorización, recuperación y parada segura. |
| SCHED-03.C — Validación operativa y despliegue | Validación integral en ENVY, posteriormente despliegue y piloto diario con usuario autorizado en TradingCorePro. | Regresión completa, comprobaciones funcionales, respaldo/recuperación según riesgo, autorización explícita para activar tarea y para enviar correo. |

En cada incremento: cambios pequeños, pruebas pertinentes, actualización del handoff y revisión de diff; antes de consolidar, suite general cuando corresponda. Sin commit ni push sin autorización. Si se requieren tablas/columnas nuevas o migraciones, revisar previamente el esquema y el mecanismo de recuperación SQL; no decidir la arquitectura de persistencia antes del diagnóstico. Si la verificación revela un riesgo transversal, adelantar su protección imprescindible. No es obligatorio completar todo SCHED para aportar valor.

### Precisiones técnicas pendientes de revisar y acordar antes de su implementación

- Determinación de calendario, cierre y fecha esperada por mercado y temporalidad, especialmente la última sesión mensual cuando hay varios mercados. Si el mercado o la vigencia no pueden acreditarse, no afirmar que existe una oportunidad nueva. Revisar la política intradiaria aparte: el soporte de disparadores existente no demuestra frescura de sus datos.
- Identidad del periodo y huella de configuración relevante (excluir preferencias de presentación/correo de la identidad económica cuando corresponda); tratamiento de modificaciones durante una ejecución. Propuesta: capturar configuración al iniciar y no mezclar revisiones.
- Comparación con referencia parcial: propuesta de mantener la última referencia válida por activo compatible; no interpretar la ausencia de un activo como venta o cierre ni comparar directamente posiciones de estrategias incompatibles. Precisar correcciones históricas y señales entre dos ejecuciones recuperadas.
- Persistencia durable del estado, identificación de tandas y del informe, atomicidad con guardado SQL, tratamiento de resultados vacíos y estados inciertos. Reutilizar contratos existentes; no fijar todavía el diseño de tablas ni formato definitivo de claves.
- Política inicial de migración de preferencias: propuesta conservadora de Scheduler desactivado si no existe el campo nuevo; ninguna configuración antigua de correo debe habilitar involuntariamente ejecuciones programadas. Revisar con el responsable.
- Definición exacta de rentabilidad y distancia al stop en el informe (propuesta: variación del precio desde entrada y distancia respecto al último cierre para largos; etiquetar moneda y porcentajes, no confundir con PnL neto ni inventar datos). Reutilizar cálculos acreditados de HIST-01 siempre que proceda.
- Auditoría de endpoints de inicio/parada existentes y permisos: quitar botones de la web no deshabilita rutas; acordar su tratamiento sin exponer controles innecesarios. Revisar identidad de proceso antes de detenerlo.

## 9. Validación integral y condiciones de puesta en funcionamiento

- [ ] Ejecución automática correcta y completa, incluida la persistencia.
- [ ] Configuración independiente; Scheduler sí/correo no, Scheduler no/correo sí y aislamiento entre usuarios.
- [ ] Primera referencia, ejecución sin novedades y recepción de informe aunque no haya cambios.
- [ ] Compra/venta pendiente y simulada, cambios de SL, posición abierta.
- [ ] Cambio de configuración sin anunciar diferencias históricas como novedades.
- [ ] Festivo, datos desactualizados, vela en formación, fallo parcial de descarga y fundamentales cuando correspondan.
- [ ] Error SQL y resultado vacío; no publicar éxito falso.
- [ ] Correo fallido y recuperación de solo el informe; estado SMTP incierto sin reenvío ciego.
- [ ] Reintentos a 5 y 20 minutos desde fallo inicial mediante reloj simulado.
- [ ] Reinicio, recuperación de última pendiente y protección de tandas/correos equivalentes.
- [ ] Convivencia con backtest manual y caché compartida.
- [ ] Origen, retención independiente y referencia protegida; sin borrado no autorizado.
- [ ] Permisos de monitorización, estados reales frente a heredados y horarios acordados.
- [ ] Suite general y validación visual del correo en escritorio/móvil.

Las pruebas iniciales no deben llamar a proveedores reales ni enviar correo. Una aprobación de diseño no autoriza la puesta en marcha de la tarea de Windows, la ejecución real, la eliminación de historial ni el envío de notificaciones. El responsable autorizará explícitamente cada operación de ese tipo. La primera puesta en producción debe ser acotada y permitir deshabilitar la tarea de forma segura sin alterar BacktestWeb.

## 10. Entrada propuesta para PROJECT_HANDOFF.md

> SCHED — definición funcional acordada el 24/12/2026. Siete bloques aprobados por el responsable: activación y correo independientes por usuario; horarios comunes (1d L-V 23:00, 1wk V 23:00, mensual tras última sesión), solo velas cerradas; recuperación de última pendiente; calidad OHLCV y fundamentales existentes sin adelantar FUND-07; backtest completo con configuración guardada y comparación automática anterior; correo diario HTML con o sin novedades; historial SQL común con origen y retención independiente autorizada; estados de cálculo/SQL/correo, dos reintentos transitorios a +5 y +20 min, recuperación y deduplicación. Especificación: docs/ESPECIFICACION_FUNCIONAL_SCHED_01.md (incorporación pendiente). Orden por incrementos SCHED-01/02/03 aprobado. Diagnóstico preliminar sobre ZIP 756ac58; ENVY/GitHub a01ffd6 y servidor 756ac58 según estado comunicado, sin nueva verificación. Código, stashes, tareas Windows, correo y producción no modificados; sin nuevas pruebas. Siguiente paso: confirmar orden, incorporar especificación a docs y verificar estado real de ENVY (Git, stashes, diferencia respecto al ZIP y pruebas base); después diagnóstico de tareas y configuración de solo lectura. Usuario único mantenedor del repositorio: agrupar comprobaciones seguras, evitar repeticiones; preservar controles de concurrencia en ejecución.

Actualizar ROADMAP con enlace a la especificación y orden aceptado sin eliminar SCHED-01/02/03. Actualizar ARCHITECTURE cuando existan contratos técnicos efectivamente implementados; manual e impacto funcional según cada entrega. No sustituir el handoff completo por una copia antigua.
