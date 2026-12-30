# TradingCore - Handoff de continuidad

## Revisión de prioridades — SQL-01 y WARM-01 (30/12/2026)

- ENVY verificado en main `471694e`, sincronizado con origin/main, árbol limpio y dos stashes WIP conservados. Documentos de partida obtenidos mediante git archive de HEAD. Sin cambios funcionales ni nuevas pruebas; se mantiene la última regresión registrada.
- Orden acordado: SQL-01, WARM-01, CARTERA-01 y CARTERA-02. Desarrollo secuencial, en conversaciones y ramas independientes, con validación y despliegue autorizado de cada funcionalidad antes de iniciar la siguiente. Esta decisión prevalece sobre prioridades históricas.
- SQL-01: consultar copias disponibles (fecha y tamaño), restaurar una copia seleccionada en entorno aislado y permitir eliminación individual previa confirmación. Verificar recuperación efectiva; no restaurar sobre producción ni clúster activo. Concretar mecanismos y permisos en su conversación. SQL-02 conserva automatización y políticas de conservación.
- WARM-01: aprovechar todo el histórico descargado disponible hasta el corte correspondiente para calcular indicadores, sin calentamientos específicos por indicador. Separar inicio de cálculo e inicio operativo elegido por el usuario; sin órdenes previas, capital ni métricas fuera del intervalo solicitado, incluido B&H. Advertir histórico insuficiente, evitar anticipación y verificar coherencia manual, Scheduler, gráficos y CSV. Diseño y pruebas pendientes.
- SCHED-03.D: validar el siguiente correo HTML automático natural y sus comprobaciones operativas en su propia línea, sin bloquear SQL-01 ni duplicar sesiones. HIST-02 cerrado; restantes pendientes conservados.
- Siguiente conversación: SQL-01 — Gestión y recuperación de copias de seguridad. Comprobar Git y revisar implementación vigente antes de modificar código. Arquitectura sin cambios; no se autoriza restauración, borrado, commit, push ni despliegue por esta planificación.

## HIST-02.5 - Cierre definitivo del alcance acordado (30/12/2026)

- HIST-02 concluido funcionalmente en ENVY y TradingCorePro, incluido el disparo diario continuo a las 20:00 Europe/Madrid. Referencia documental ENVY/GitHub main `4a88757`, árbol limpio, ZIP exacto y cuatro documentos compartidos coincidentes; servidor main `5a844c7`, un commit documental por detrás, dos lanzadores no versionados y stash esperado conservados. Ambas tareas Windows Running; Scheduler running desde 30/12 19:17:03Z, próximo cron juan 31/12 20:00 Madrid. No se modificaron servicios, configuración, código ni stashes.
- Cron del 29/12: recepción del correo confirmada previamente por el responsable. Cron del 30/12: estado JSON ok, 19:00:00–19:00:05 UTC (20:00 Madrid), 4 resultados, 485 registros de diario, mail_status=sent. No se confirma recepción del 30 solo a partir de ese estado. Ambos cron corresponden al código anterior al nuevo informe HTML.
- Consulta PostgreSQL de solo lectura y rollback: tanda 66 (29/12, IDs 93171–93174) y 67 (30/12, IDs 93175–93178) de juan, cuatro activos por tanda: ACS.MC, AENA.MC, SAN.MC y TEF.MC. Fecha final solicitada y última vela de cada activo coinciden con la fecha de su tanda; cierres respectivos del 29: 88.000, 28.140, 10.770, 3.735; del 30: 87.900, 28.100, 10.800, 3.756. Momentum desactivado; ocho instantáneas válidas, 40/40 valores técnicos disponibles, fechas/periodos y métricas acreditados en 8/8 activos; cero operaciones cerradas en todos. Retención consentida, límite 5, tandas 65–67 existentes; el responsable confirma borrado manual de tandas anteriores. No se atribuye esa reducción a la retención automática ni se vuelve a probar su borrado.
- Validación funcional final por el responsable en tanda 67: Seguimiento muestra cierres, MOM, EMA-MOM y diferencia; Evaluación muestra cero cerradas, PF y Win Rate N/D; 4/4 gráficos con coincidencia de métricas, diario, estado final y 5/5 valores técnicos (20/20 contrastados). Se consolida con las validaciones anteriores de detalle/admin, histórico sin instantánea, vistas personalizables y ordenación múltiple. La regeneración no constituye una instantánea original ni certifica identidad de todas las series.
- Alcance acordado HIST-02 cerrado: A-C de .3 completos, D filtros en standby con diseño disponible para recordar y retomar si se necesita; E persistencia de preferencias pendiente, no iniciar ahora. Modalidades futuras de gráfico y fundamentales pendientes. WARM-01 siguiente desarrollo funcional prioritario independiente. SCHED-03.D conserva la validación del primer correo HTML automático y comprobaciones de esa futura tanda en su propia línea; no bloquea el cierre de HIST-02.
- No se repitieron regresión, backtests ni correos. Últimas regresiones HIST-02: ENVY 790/25/41, servidor 789/1 skipped/25/41; regresiones posteriores SCHED-03.D: ENVY 810/39/41, servidor 809/1 skipped/39/41. Cierre exclusivamente documental, pendiente autorización de commit/push y sincronización documental del servidor sin detener tareas.

## SCHED-03.D - Despliegue conjunto y correo manual recibido (30/12/2026)

- Ampliación consolidada en `5a844c7`, integrada por fast-forward desde `87c4089` en main y publicada en GitHub. ENVY, GitHub y TradingCorePro sincronizados en main `5a844c7` tras despliegue autorizado. En servidor, actualización directa desde `3c021a5` (dos commits, 13 archivos, 444 inserciones/100 eliminaciones), sin migración SQL ni nuevas dependencias. Se conservan los dos lanzadores locales no versionados, hashes antes/después coincidentes; no se actuó sobre stashes. PostgreSQL no se detuvo. No se creó respaldo SQL adicional específico por tratarse de cambio de código sin migración/persistencia nueva; se conserva el respaldo anterior, que no cubre tandas posteriores a su fecha.
- Antes del despliegue se comprobó el cron real de juan del 30/12/2026: 20:00:00–20:00:05 Europe/Madrid, intervalo 1d, corte 30/12/2026 20:00+01:00, 4 resultados, 485 registros de diario (no 485 operaciones cerradas), correo=sent, con el código anterior. El responsable confirmó ausencia de backtest manual en curso. Ambas tareas detenidas en Ready, puerto 5000 libre y sin procesos Python asociados; no se repitió el backtest ni se envió de nuevo el informe de juan. La consulta de tanda SQL, vela/instantáneas y retención del 29/30 se completó después en el cierre HIST-02.5; la recepción del 29 está confirmada por captura y los logs del 30 acreditan finalización y aceptación SMTP, no necesariamente recepción.
- Regresión del servidor **809 passed, 1 skipped, 39 warnings, 41 subtests passed in 21.67s**, coherente con ENVY (810/39/41). Resumen del servidor: 20 avisos de posiciones abiertas en test_motor01_scheduler_flow, 15 en test_motor01_system_history, más 4 avisos ya conocidos (precio superior a capital, margen insuficiente, posición abierta en ruta web y FutureWarning de plot). No se identifican nuevos tipos de advertencia; la omisión es compatible con el patrón previo, no se reidentificó la prueba omitida.
- Ambas tareas Windows reiniciadas y en Running; BacktestWeb escucha en puerto 5000 y devuelve HTTP 200 en su dirección configurada. JSON Scheduler running desde 30/12/2026 19:17:03Z (20:17:03 Madrid); _refresh_jobs cada seis horas, único job de backtest juan (1d), cron L-V 20:00 Europe/Madrid, próxima ejecución 31/12/2026 20:00+01:00. No se cambiaron configuración ni credenciales SMTP de juan, ni se lanzó --ahora.
- Validación real manual autorizada en TradingCorePro: usuario de pruebas europa, intervalo diario, fechas/SL/activos revisados por el responsable. Se guardó y recargó su configuración con Scheduler y retención automática desactivados, Enviar Mail activo y destinatario personal autorizado. El responsable ejecutó el backtest desde la interfaz, confirma recepción correcta del correo HTML y coincidencia de valores con la misma tanda en Seguimiento de activos. No se aportó captura del mensaje ni salida con ID de tanda, recuento de activos o confirmación independiente del log SMTP de esta ejecución; la recepción y comparación son confirmación funcional directa del responsable. La configuración de prueba de europa permanece con correo activo; no se alteraron otros usuarios.
- Estado: entrega manual desplegada y validada de extremo a extremo según responsable; correo automático HTML desplegado y acreditado con pruebas simuladas, pendiente primera recepción real del cron natural de juan (previsto 31/12 a las 20:00 si permanece operativo) y comprobar estado/vela, tanda SQL, instantáneas y retención. Si falta vela objetivo o no hay resultados, no forzar otro backtest ni correo; seguir protección existente. No requiere nuevo despliegue funcional para estas comprobaciones. Consolidar/publicar esta documentación solo con autorización; no reiniciar servicios por documentación. WARM-01 conserva prioridad independiente tras la validación acordada.

## SCHED-03.D - Ampliación del informe HTML a ejecuciones manuales (30/12/2026) — validación previa al despliegue

- La entrega automática inicial se consolidó en `87c4089`, integrada por fast-forward en main y publicada en GitHub. TradingCorePro confirmó main `3c021a5`, una revisión por detrás en ese momento; ambos servicios Running y lectura del reloj 19:54:43, por lo que se aplazó el despliegue para no interferir con el cron de las 20:00. No se realizó ninguna intervención operativa. El responsable amplía el alcance: mismo informe HTML y alternativa de texto para todo backtest manual o automático con Enviar Mail activo y destinatario configurado. Se acuerda un único despliegue conjunto.
- ENVY: rama `feature/sched-03-d` limpia en `87c4089` antes del ajuste. Parche de tres archivos: Backtest.py elimina la rama de formato antiguo y el argumento scheduled_report, usando siempre load_tracking_rows/render_tracking_report tras guardado SQL confirmado cuando el correo está solicitado y hay destinatario; elimina espacios exteriores del destinatario de texto. backtest_scheduler.py elimina el argumento de formato, mantiene daily_close_cutoff. No cambia la interfaz, el consentimiento por usuario, el transporte SMTP, el horario, la retención, la consulta SQL ni el motor. La fecha final manual sigue siendo la escogida, el corte diario pertenece al Scheduler. El correo manual es independiente de scheduler_activo; no se consulta ni envía el informe cuando el switch está apagado o el destinatario es None/vacío/blanco; si se solicita sin destinatario o falla la preparación/transporte, mail_status=error con SQL preservado, sin reintentos. La ruta web conserva su tratamiento de resultados y los avisos de correo se registran en log; no se añade aviso nuevo al panel manual.
- Pruebas: ampliados los casos de `test_motor01_scheduler_flow.py` para lanzamiento manual sin corte diario, Scheduler desactivado, correo desactivado pese a preferencia previa, destinatario ausente/blanco, destinatario de formulario distinto del guardado, fallo de transporte y recuperación de tanda. Conserva pruebas de los dos modelos y flujo automático. ENVY: **77 pruebas específicas superadas**, regresión **810 passed, 39 warnings, 41 subtests passed**; diez pruebas adicionales frente a 800/29/41. Diez advertencias adicionales coherentes con casos de motor de posiciones abiertas; no se facilitó el resumen detallado de advertencias de esta última regresión. git diff --check correcto. No se enviaron correos reales ni se repitió la vista previa SQL, porque el renderizador validado de seis activos no cambia.
- Estado: ampliación validada en ENVY con pruebas simuladas, pendiente consolidación del código/documentación, integración en main, publicación y despliegue expresamente autorizados. No se ha comprobado el resultado del cron del 30/12 ni la recepción real del nuevo informe manual/automático; verificar ausencia de ejecución en curso antes de intervenir y, tras desplegar, validar siguiente cron natural sin duplicar la sesión. Cualquier prueba manual real con correo requiere permiso y destinatario autorizado; no cambiar preferencias de juan ni retención para probar. WARM-01 conserva prioridad posterior a la validación acordada.

## SCHED-03.D - Informe automático HTML validado en ENVY (30/12/2026) — primera entrega, posteriormente ampliada

- Rama `feature/sched-03-d` creada desde `3c021a5`; HEAD, árbol limpio inicial y compatibilidad del ZIP TradingCore_3c021a5.zip verificados antes del parche. Diez archivos funcionales/de pruebas (seis modificados y cuatro nuevos), `git diff --check` correcto en ENVY; consolidado posteriormente en `87c4089` y publicado en main. No se ha intervenido en TradingCorePro, ni se han alterado stashes, tareas Windows, preferencias, correo SMTP o lanzadores.
- El responsable confirma recepción del informe automático de juan del 29/12/2026 a las 20:00 (captura del mensaje procedente de la cuenta dedicada), con cuatro activos y estado/stops en texto. Se decide enriquecer exclusivamente el correo automático usando Seguimiento de activos de HIST-02. La recepción acredita el envío de ese mensaje, no por sí sola el estado final del proceso, fecha efectiva de las velas, nueva tanda SQL, retención ni contraste técnico de producción; estas verificaciones de cron posterior al despliegue no se han realizado en este incremento.
- Diez columnas en el orden predeterminado del catálogo: SÍMBOLO, CIERRE, MOM, EMA-MOM, Δ MOM (pp), RENT., ÚLTIMO CAMBIO, ESTADO, STOP LOSS, DIST. SL. Sin GRÁFICO ni controles interactivos, sin configuración de columnas del correo ni comparación de novedades. Orden alfabético por símbolo, dos decimales como en Seguimiento, dirección por variación sin redondear, colores equivalentes, N/D distinto de cero, estado/unidades/señales pendientes y stops por posición individual; última compra/venta sin ACT_SL. Diseño HTML compacto con estilos en línea, alternativa de texto con las mismas columnas, asunto, advertencia de simulación y avisos de omisiones/incidencias de datos conservados.
- `history_queries.latest_position_events` comparte consulta de última compra/venta con la vista SQL; `history_email.load_tracking_rows` consulta los IDs confirmados por save_backtest_batch y el propietario de una única tanda, comprueba recuperación completa y reutiliza stored_params, stored_execution_state, asset_summary y project_history_row. No recalcula indicadores ni reejecuta, no añade persistencia ni distingue el origen de tandas. `scheduled_report=True` solo en la llamada del Scheduler (incluye --ahora y demás intervalos), independiente del corte diario y de enviar_mail; no se guarda en parámetros. El correo manual conserva su cuerpo de texto previo. utils_mail admite HTML opcional como multipart/alternative dentro del mensaje, compatible con adjuntos y confirmación de SMTP previa. Si no se puede recuperar la tanda o preparar el correo, se conserva el SQL y el envío no se confirma (estado parcial si estaba solicitado); sin reenvíos ni reintentos nuevos.
- Pruebas específicas ENVY: **67 passed, 10 warnings in 8.09s**. Regresión general: **800 passed, 29 warnings, 41 subtests passed in 20.89s** frente a 790/25/41; diez pruebas adicionales y cuatro avisos adicionales conocidos por posiciones abiertas en los casos añadidos de motor (sin nuevos tipos de advertencia). Pruebas de aislamiento SQL con SQLite en memoria, MIME simulado, flujo de Scheduler, fallo de preparación del informe, correo manual y desactivación de correo; no se enviaron correos reales ni se realizaron descargas externas durante las pruebas.
- Validación funcional ENVY: vista previa HTML generada en Downloads a partir de la última tanda existente de europa, mediante transacción PostgreSQL de solo lectura y rollback, sin nuevas ejecuciones ni correos. Seis filas ACS.MC, ACX.MC, AENA.MC, ELE.MC, IBE.MC y SAN.MC visibles, cinco Dentro y SAN.MC Fuera/N/D; IBE.MC MOM 0,00 % diferenciado de N/D, flechas y colores visibles. El responsable comparó la misma tanda en Seguimiento y confirma coincidencia de valores; no se ha capturado la salida con ID de tanda ni verificado la renderización en un cliente de correo real.
- Siguiente paso: verificar documentación y consolidar previa autorización, integrar en main y publicar solo si se autoriza. Despliegue en TradingCorePro únicamente autorizado y fuera de ejecución activa; conservar programación y configuración existentes. Validar siguiente disparo natural y recepción/visualización del HTML, estado/vela, tanda SQL, instantáneas y retención; no repetir una sesión ya procesada ni enviar una prueba real sin permiso. WARM-01 conserva prioridad como desarrollo independiente posterior a las validaciones acordadas; no ampliar SCHED-03.D con otras funcionalidades.

## HIST-02.5 y SCHED-03.C - Despliegue verificado y piloto recibido (28/12/2026)

- HIST-02 y horario 20:00 desplegados en TradingCorePro. ENVY, GitHub y servidor confirmados en main `31d508b` (feature/hist-02 también sincronizada); ZIP TradingCore_31d508b.zip verificado `31d508b1698f8abcba3cbcc7188153e02fccf865`. Despliegue desde `25383e7` por fast-forward, 33 archivos, 2139 inserciones/104 eliminaciones, sin migración SQL ni reinstalación de dependencias. Dos stashes WIP de ENVY y stash de servidor conservados; hashes de ambos lanzadores locales start_web_unattended.ps1 y start_scheduler_unattended.ps1 sin cambios.
- Antes del despliegue, primer disparo cron real de juan con código anterior y horario 23:00: 28/12/2026 23:00:00–23:00:11 Europe/Madrid (22:00:00–22:00:11 UTC), estado ok, 4 resultados, 485 registros de diario, correo sent. SQL de solo lectura: tanda 65, IDs 93167–93170, cierre efectivo/última vela 28/12/2026 para SAN.MC 10,700, ACS.MC 88,350, TEF.MC 3,728, AENA.MC 28,360; 4/4 métricas acreditadas. Retención consentida, límite 5, tandas 61–65 conservadas. Sin repetir backtest ni correo, ni alterar configuración de juan.
- Correo: Backtesting/logs/backtest_scheduler.log confirma a las 23:00:11 SMTP aceptó mensaje para un destinatario y mail de estado aceptado. El responsable confirma recepción en otro equipo; incidencia observada de sincronización de Outlook en ENVY, no del transporte TradingCore. No se reenviaron mensajes ni cambiaron credenciales. SCHED-03.C (piloto original de disparo continuo, SQL, retención y correo) validado de extremo a extremo.
- Ambas tareas Windows TradingCore_BacktestWeb y TradingCore_BacktestScheduler detenidas en Ready, sin procesos Python asociados; PostgreSQL permaneció operativo. Respaldo preventivo posterior a tanda 65: C:\TradingCore\backups\trading_db_pre_31d508b_20261228_232539.dump, 107947456 bytes; herramientas de instalación C:\TradingCore\pgsql\bin, pg_dump formato custom y lectura completa con pg_restore --file=NUL correctas. Primer intento con ruta PostgreSQL 16 no creó archivo; corregido detectando proceso del puerto 5433. No se hizo restauración de prueba; no restaurar ni sobrescribir datos posteriores sin revisión y autorización.
- Regresión despliegue: ENVY 790 passed, 25 warnings, 41 subtests; TradingCorePro **789 passed, 1 skipped, 25 warnings, 41 subtests passed in 18.54s** (omisión compatible con la conocida). BacktestWeb y Scheduler continuo reiniciados mediante tareas existentes, Running; JSON/job confirma único usuario juan, cron L-V 20:00 Europe/Madrid, próxima ejecución 29/12/2026 20:00+01:00, última ejecución anterior ok/4/sent conservada. No lanzar --ahora para la sesión ya procesada.
- Validación visual real en TradingCorePro con juan: tanda 65 en Seguimiento y Evaluación conserva 4 activos, rentabilidad media +175,12 %, B&H +173,37 %, cero cerradas, 4 abiertas, PF/Win Rate N/D; MOM, EMA-MOM y diferencia N/D por ausencia de instantánea anterior; controles Columnas/Ordenación visibles. Detalle y gráfico de SAN.MC confirmados (rentabilidad +249,60 %, 3267 uds., contraste técnico no verificable 0/5). Etiqueta BASE (1d), modelo Close/Close, bloque de condiciones de estrategia no revisado en este despliegue; no atribuir a HIST-02 ni cambiar configuración para forzar señales. La supervisión del horario se verificó por CLI/JSON; panel admin en ENVY previamente validado.
- Estado: alcance HIST-02 acordado desplegado y validado en ENVY y en históricos de producción; SCHED-03.C original completado. La comprobación operativa posterior quedó completada el 30/12/2026 (tandas 66 y 67, ver cierre definitivo HIST-02.5). No repetir pruebas por este commit exclusivamente documental.
- Continuidad: HIST-02.3.D filtros sigue en standby con diseño D.1–D.3 documentado; E preferencias persistentes pendiente, fundamentales futuros, gráfico original/actualizado y horario individual por usuario documentados sin implementación. WARM-01 siguiente desarrollo prioritario independiente tras validación operativa, en conversación nueva, con ZIP/estado Git actualizado y sin intervenir en producción sin autorización.

## HIST-02.4.3/4 y .5 - Cierre funcional en ENVY, despliegue pendiente (28/12/2026)

- Rama feature/hist-02, HEAD y origin/feature/hist-02 en `8e155b7`, ZIP TradingCore_8e155b7.zip verificado: `8e155b7bb20210c8724953a780bfd86e52e6430b`; main y origin/main en `3e9d518`. Árbol limpio y dos stashes WIP conservados. HIST-02.4.2 consolidado en `62797da`; horario diario a las 20:00 integrado en main (`3e9d518`) y después en HIST-02 (`8e155b7`); conflictos exclusivamente documentales resueltos conservando ambas líneas. Regresión conjunta ENVY **790 passed, 25 warnings, 41 subtests passed in 33.13s**; tres pruebas más que 787 de HIST-02.4.2, mismas advertencias conocidas. Sin cambios de código posteriores. Esta actualización es documental; no requiere repetir regresión en ENVY.
- HIST-02.4.3 manual: europa tanda 4, seis activos, 1d EMA 5/30, Momentum activo 14/9, posición inicial diagnóstica activa, Close/Open, sin correo ni retención. Rango solicitado 01/01/2025–27/12/2026, última vela 24/12/2026. Consulta local PostgreSQL solo lectura: 6/6 instantáneas y métricas válidas, fechas/periodos acreditados, instantáneas técnicas idénticas a tanda 3 con Momentum desactivado; SAN.MC gráfico 5/5 y contraste previo coincidente. Rent. media +45,35 %, B&H +83,13 %, 56 cerradas y 5 abiertas. Diferencia de rentabilidad frente a tanda 3 no se atribuye a Momentum: también cambió posición inicial diagnóstica (False a True), sin aislar experimentalmente su efecto.
- HIST-02.4.3 Scheduler real en modo puntual --ahora, 28/12/2026 a las 20:02:12 Madrid, única cuenta europa, corte 28/12/2026 20:00. Yahoo actualizó seis cachés y el mecanismo de validación acreditó vela objetivo del 28/12 para todos; 3048 registros, 6 resultados en una transacción SQL, 4,12 s, estado ok, 692 registros de diario (no operaciones cerradas), correo not_requested, sin retención, proceso stopped al finalizar. No es prueba del disparo cron continuo; acredita ruta real del Scheduler y disponibilidad de la vela a las 20:00 para estos seis activos, no para todos los mercados ni todos los días.
- Verificación SQL solo lectura: tandas 1–5 conservadas; tanda 5 IDs 85106–85111, seis instantáneas válidas, fecha final 2026-12-28T00:00:00, Momentum activo y periodos 14/9, estado/métricas válidos. IBE.MC cierre 23,94, MOM exactamente 0, EMA-MOM 0,605300 %, N/D diferenciado de cero. Sin nuevas escrituras al consultar gráficos, según comprobación funcional del responsable.
- HIST-02.4.4: BacktestWeb reiniciado; admin confirma panel Scheduler detenido, único job europa L-V 20:00, estado ok, 6 resultados/692 registros. Seguimiento y Evaluación de tanda 5 coherentes con SQL: 6 activos rentables, rentabilidad media +45,11 %, B&H +82,67 %, diferencia -37,56 pp, 56 cerradas, 5 abiertas, Win Rate ponderado 42,86 %. Detalle de IBE.MC ID 85110: rent. +58,25 %, B&H +90,76 %, 9 cerradas, 1 abierta de 661 uds., último cierre 23,94, SL 20,35, distancia 15 %, Sharpe 1,47, Max DD -15,31 %, PF 4,61 y Win Rate 44,44 %, acceso desde símbolo y gráfico desde detalle. En los seis gráficos de tanda 5 coinciden métricas, diario, estado y 5/5 valores técnicos (30/30); tanda 2 sin instantánea conserva N/D, métricas, detalle/gráfico y aviso no verificable. No se generaron nuevas tandas al consultar. Validaciones previas de A-C con perfil normal se conservan; pruebas actuales amplían cobertura admin.
- Alcance acordado de HIST-02 en ENVY completado: instantánea técnica, dos vistas, catálogo ampliable, personalización visible/orden, ordenación múltiple, contraste y compatibilidad histórica. D queda standby (diseño documentado), E pendiente; sin filtros, persistencia de preferencias, fundamentales nuevos, gráfico original ni gráfico extendido. WARM-01 siguiente desarrollo funcional independiente tras despliegue/validación SCHED; horario individual por usuario futuro. No se ha modificado esquema SQL ni reglas operativas.
- Siguiente paso: consolidar documentación, integrar feature/hist-02 en main por fast-forward y push solo con autorización. El responsable acuerda validar primero ENVY antes de desplegar conjuntamente HIST-02 y horario en TradingCorePro. Comprobar Git, lanzadores locales/stashes, estado de tareas, SQL/respaldo y si juan ya ejecutó con horario anterior. No interrumpir backtest en curso, no duplicar tanda/correo ni lanzar a juan si ya procesó la sesión. Despliegue autorizado, pruebas en servidor, reiniciar BacktestWeb y Scheduler continuo, confirmar nuevo cron 20:00 y validar estado, vela, SQL, retención consentida y correo del piloto. Si el primer disparo a las 20:00 ya pasó, no asumir recuperación automática; acordar ejecución puntual o siguiente disparo con el responsable. TradingCorePro no intervenido durante HIST-02; última referencia funcional desplegada 25383e7, estado real pendiente de comprobar. HIST-02.5 y SCHED-03.C no se consideran cerrados hasta esa validación.

## SCHED - Adelanto del horario diario a las 20:00 (28/12/2026)

- Decisión aprobada: horario habitual 1d L-V 20:00 Europe/Madrid, sustituyendo el corte y disparo de las 23:00 para los mercados actualmente acotados del piloto. No es un cierre universal de mercados; conservar acreditación de vela objetivo, caché posterior al corte, omisiones ante ausencia y protección de concurrencia. No modificar otros intervalos, estrategia, permisos, retención ni correo.
- ENVY: rama independiente fix/scheduler-horario-diario desde main `85f5d4a` (ZIP verificado 85f5d4a2a0d2caec588a5a6a49a2ca6df0fec9c0), árbol limpio y 740 passed, 22 warnings antes del ajuste. HIST-02 preservado en feature/hist-02 `62797da`, 787 passed, 25 warnings, 41 subtests; tanda manual 4 de europa validada, seis instantáneas 14/9 con Momentum activo idénticas a tanda 3 con Momentum desactivado; SAN.MC gráfico 5/5. En ese momento quedaban pendientes Scheduler real y validación conjunta de HIST-02 (validados posteriormente, ver sección de cierre). Stashes conservados.
- Cambio acotado: constante DAILY_SCHEDULER_HOUR de 23 a 20, utilizada por corte, trigger diario y etiqueta web; actualización del mensaje de fallback y pruebas de límites, fin de semana, UTC/invierno y siguiente disparo. Validación ENVY: 743 passed, 22 warnings in 31.00s; --estado confirma un job de europa a las 20:00, Scheduler no iniciado. Despliegue pendiente. El proceso continuo y BacktestWeb deberán reiniciarse tras desplegar para cargar el nuevo horario; comprobar que no haya ejecución en curso ni segundo proceso, y próxima ejecución efectiva. Si se supera el nuevo corte antes del arranque, no suponer que el cron recupera automáticamente el disparo: acordar ejecución puntual o esperar el siguiente. No duplicar la tanda ni el correo.
- Horarios configurables por usuario: evolución futura documentada, sin implementar ni elevar prioridad; coordinar horario/corte y disponibilidad según mercados/zona, preservar configuración y evitar atribuir una vela en formación a un cierre. Ajuste validado e integrado en main (3e9d518); integración en feature/hist-02 validada en ENVY: 790 passed, 25 warnings, 41 subtests passed in 33.13s; Scheduler diario a las 20:00 confirmado; retomar HIST-02.4.3/4 y cierre. Primera ejecución real de juan todavía pendiente; las referencias históricas a las 23:00 recogen el horario anterior.

## HIST-02.4.2 - Contraste técnico de gráficos validado en ENVY (28/12/2026)

- Rama feature/hist-02; base documental `1494fd7` sincronizada con GitHub antes de aplicar los dos parches funcionales, ZIP verificado `1494fd7242ae9063d0eee5130cf3ef97b47d35cc`. Cambios en routes/graph_data.py, routes/main_bp.py, tests/web/test_routes.py y nuevo tests/unit/test_graph_indicators_comparison.py. Consolidado en `62797da` mediante commit/push autorizado; main permanecía en `85f5d4a` en ese momento. Sin intervención en TradingCorePro ni en stashes.
- `_run_graph_backtest` transporta la instantánea técnica del activo ya calculada por el runner; `_graph_indicator_comparison` valida esquema, fecha de cada instantánea frente a su estado final, periodos acreditados por configuración histórica y comparabilidad de fecha/periodos. Contrasta MOM, EMA-MOM, sus dos variaciones y MOM menos EMA-MOM en valores brutos con tolerancia absoluta 1e-8 (% o pp), sin tolerancia relativa; un cambio de signo de las variaciones se considera diferencia aunque esté dentro de tolerancia. N/D no equivale a cero ni acredita coincidencia; diferencia constatada prevalece sobre ausencia parcial.
- El aviso de origen distingue coincidencia, discrepancias y contraste no verificable por completo, con contador de valores contrastados y detalle de diferencias/ausencias; conserva por separado el contraste previo de métricas, diario y estado final. La regeneración vuelve a ejecutar la estrategia con configuración y periodo históricos, usando caché OHLCV disponible (puede actualizarla desde Yahoo según política de descarga); no amplía el periodo hasta hoy, ni escribe resultados SQL. No modifica fórmulas, motor, renderizador, permisos ni históricos. Una coincidencia 5/5 no garantiza identidad de todas las series del gráfico ni acredita una instantánea original.
- Validación funcional real aprobada tras reiniciar BacktestWeb en ENVY: los seis activos de la tanda 3 de europa (ACS.MC, ACX.MC, AENA.MC, ELE.MC, IBE.MC y SAN.MC) muestran coincidencia de 5/5 valores técnicos (30/30 en total). SAN.MC también muestra coincidencia de métricas, diario y estado final. ACS.MC de tanda 2, anterior a la persistencia técnica, conserva gráfico y muestra contraste no verificable 0/5 por ausencia de instantánea SQL. No se ha provocado una discrepancia real ni alterado datos de mercado para comprobarla; sus casos se cubren con pruebas automatizadas.
- Pruebas específicas ENVY: 84 passed, 2 warnings, 41 subtests (17.70s); regresión general **787 passed, 25 warnings, 41 subtests passed in 29.48s**. Mismas 25 advertencias conocidas que en C. git diff --check con cr-at-eol correcto y cuatro archivos funcionales previstos.
- Decisión funcional aprobada: documentar como evolución futura sin implementar ni elevar prioridad las modalidades de gráfico original (conservar instantánea fiel y trazable del backtest) y gráfico actualizado (extender el periodo hasta la última cotización disponible, explícitamente distinto del histórico). Historial actual sigue mostrando la regeneración contrastada para el periodo original. Ninguna modalidad futura debe sobrescribir los resultados históricos; diseño, almacenamiento y validación se decidirán cuando se retomen. Ver ROADMAP.md.
- Siguiente paso: consolidar HIST-02.4.2 y continuar HIST-02.4.3, validación real manual/Scheduler en ENVY; .4 validación conjunta de vistas, detalle y gráficos; .5 cierre y despliegue solo autorizado tras verificar piloto. D sigue en standby y E pendiente. WARM-01 independiente conserva su prioridad posterior a HIST-02 y validaciones operativas de SCHED. No intervenir en TradingCorePro durante el piloto de juan previsto el 28/12/2026 a las 23:00 Europe/Madrid.

## HIST-02.4.1 - Diagnóstico de regeneración y decisión WARM-01 (28/12/2026)

- Rama feature/hist-02, HEAD y origin/feature/hist-02 confirmados en `6984d6c`, árbol limpio, según última salida de ENVY. ZIP TradingCore_6984d6c.zip verificado: `6984d6c30d4cc30bf7e66c0ef17abbddd8489302`. C consolidado en `3c2c558`; el commit posterior es solo documental (D standby, E pendiente). Línea base ENVY 767 passed, 25 warnings, 26 subtests; 6 pruebas JavaScript en ChatGPT. Diagnóstico de solo lectura y cálculo sintético local; sin cambios funcionales, nuevas ejecuciones reales, descargas externas ni pruebas generales repetidas. Main permanece en `85f5d4a` según última comprobación. No tocar stashes ni TradingCorePro durante piloto de juan previsto hoy 28/12/2026 a las 23:00 Europe/Madrid.
- Flujo gráfico actual: `main_bp.ver_grafico_completo` autoriza propietario/admin y prioriza regeneración bajo demanda; fallback gráfico almacenado con origen no verificado. `config_helpers._build_effective_graph_config` usa configuración histórica, fechas e intervalo, excluye _execution_state/_history_metrics/_history_indicators; `graph_data` obtiene un único activo y reejecuta el runner. Fundamentales, si activos, se reconstruyen localmente desde EPS normalizado sin ranking ni descarga fundamental externa. La consulta puede usar/actualizar caché OHLCV, no reescribir resultados SQL.
- `graph_data._graph_comparison` comprueba seis métricas SQL (rentabilidad, DD, cerradas, Sharpe, PF, Win Rate), diario mediante Counter de firmas y estado final (incluidos fecha y cierre, patrimonio, posiciones, señales), con compatibilidad de bandera stop nativo antigua. No compara los cinco valores de la instantánea técnica final ni sus periodos. `run_multi_symbol_backtest` ya los produce en results.attrs['history_indicators'] al regenerar, pero `_run_graph_backtest` solo devuelve objeto Backtest, métricas, diario y estado. `graph_render._augment_native_layout` dibuja MOM/EMA-MOM con las mismas funciones y periodos sobre las velas del backtest regenerado.
- Experimento sintético sobre 60 velas, MOM 14/EMA 9, revisando solo un cierre previo: última fecha y cierre 110 idénticos, MOM 6,91927512 frente a 4,82281875 %, EMA-MOM 7,06258353 frente a 6,66219218 %. Esto acredita que el último cierre no garantiza igualdad de indicadores; no prueba que exista una discrepancia real ni que todo el contraste económico coincida. SAN.MC de tanda 3 ya había coincidido con SQL en ENVY. El responsable aprueba HIST-02.4.2 acotado: reutilizar instantánea del runner, validar metadatos/periodos/fecha y disponibilidad frente a SQL, contrastar valores brutos con tolerancia numérica explícita a definir en pruebas, distinguir coincidencia/discrepancia/no verificable y ampliar el aviso existente. No reconstruir históricos ausentes, no forzar cero para N/D, no atribuir automáticamente diferencias a revisiones del proveedor. Sin alterar renderizador, fórmulas, cálculos, permisos ni persistencia SQL.
- Calentamiento: `Data_download.descargar_datos_YF` recorta `data_to_use.loc[start_dt:end_dt]` pese al comentario de warm-up; no suministra velas anteriores al inicio operativo. El motor calcula EMA/RSI/MACD/otros indicadores sobre ese intervalo y MOM se calcula fuera de Strategy.I; el panel gráfico usa el mismo rango nativo. Experimento sintético confirma primeras velas válidas MOM 14 y EMA-MOM 9 en índices 14 y 22 (velas 15 y 23), y que incluir 30 velas previas modifica EMA-MOM final (7,05668835 % sin precalentamiento, 7,06258353 % con él) aunque MOM final coincida. No se debe incorporar precalentamiento solo al gráfico sin distinguirlo de los indicadores operativos; podría provocar discrepancias aparentes. El tiempo suficiente para estabilización de medias recursivas no equivale a su mínimo de validez.
- Decisión aprobada: elevar WARM-01 como siguiente desarrollo funcional prioritario tras HIST-02 y las validaciones operativas necesarias de SCHED; desarrollo independiente, no incluido en HIST-02.4.2. Diseñar precalentamiento opcional con datos anteriores, sin look-ahead, separar cálculo/operativa/métricas y B&H, sin operar en velas previas, conservar configuraciones y resultados históricos previos; coherencia manual/Scheduler/gráfico/CSV, cobertura real por indicador e intervalo y trazabilidad, coordinación DATOS-01. Diseño detallado y pruebas se harán en su propia conversación; no hay código WARM-01 ni calendario de despliegue aprobado.
- Secuencia HIST-02.4 acordada: .1 diagnóstico concluido; .2 contraste técnico al regenerar (siguiente incremento en ENVY); .3 integración real manual/Scheduler en ENVY; .4 validación conjunta de vistas, detalle y gráficos. HIST-02.5 regresión, documentación y despliegue únicamente con autorización y tras validar piloto. D continúa en standby y E sin iniciar por ahora. Documentación de .1 pendiente de consolidación; no iniciar WARM-01 hasta decisión de continuidad.

## HIST-02.3 - Pausa funcional acordada: filtros en standby (27/12/2026)

- El responsable considera suficiente la funcionalidad actual y decide aplazar HIST-02.3.D sin cancelarlo. A, B y C completados y validados en ENVY. Commit `3c2c558` (HEAD y origin/feature/hist-02 confirmados, árbol limpio): ordenación múltiple y documentación de C consolidadas; 767 passed, 25 warnings, 26 subtests; 6 pruebas JavaScript en ChatGPT y nueve comprobaciones funcionales de C aprobadas. Main permanece en `85f5d4a` según última comprobación. Esta actualización es exclusivamente documental.
- D queda diseñado a nivel funcional, sin código de filtrado implementado ni pruebas nuevas: D.1 modelo común y comparadores según catálogo, D.2 interfaz de filtro por columna, D.3 integración de filtros combinados, contador visible/total, limpieza y validación. Los criterios y decisiones de interfaz pendientes se revisarán al retomarlo. Ver ROADMAP.md, sección HIST-02. No basta activar una opción: se requerirá implementación y validación.
- E (persistencia de columnas y prioridades por usuario/vista) queda igualmente pendiente, sin iniciar por ahora; la configuración actual solo permanece durante la página. HIST-02.4/5 siguen pendientes: contrastar gráficos regenerados, validar flujos manual/Scheduler y posteriormente pruebas/documentación/despliegue autorizado. No considerar HIST-02 desplegado ni cerrado íntegramente por la pausa de D.
- Recordatorio de continuidad: cuando se plantee seleccionar activos por valores, rangos, fechas o dirección, añadir filtros estilo Excel o revisar el roadmap del historial, recordar que HIST-02.3.D ya tiene alcance documentado y está en standby; ofrecer retomarlo desde D.1 con la versión real vigente. No añadirlo de nuevo como funcionalidad distinta ni reanudarlo automáticamente.
- Preservar la rama feature/hist-02, stashes y resultados; no intervenir en TradingCorePro durante el piloto de juan previsto el 28/12/2026 a las 23:00 Europe/Madrid. Sin merge ni despliegue en esta pausa.

## HIST-02.3.C - Ordenación múltiple validada en ENVY (27/12/2026)

- Rama feature/hist-02; HIST-02.3.B consolidado y sincronizado en `6e82aac` (HEAD y origin/feature/hist-02 confirmados antes de C); main sigue en `85f5d4a` según última comprobación. ZIP verificado `6e82aac4334d1c627c7b9192ccb8c2350df85850`. Parche C aplicado sobre dos archivos existentes (`_tab_historial.html`, `tests/web/test_csv_export_help.py`) y dos nuevos (`static/js/history_sort.js`, `tests/js/test_history_sort.js`); formato correcto con cr-at-eol. C consolidado posteriormente en `3c2c558`; sin intervención en TradingCorePro ni en stashes.
- Ordenación global para todas las tandas de la vista, mediante criterios ordenados {key, direction} en memoria por vista. Botón Ordenación con borrador, Añadir, Subir/Bajar, Quitar, sentido, Aplicar/Cancelar y Restablecer por símbolo. Clic en cabecera no activa sustituye por criterio ascendente único; Mayús+clic añade al final; un criterio activo alterna ascendente, descendente y desactivación individual. Cabeceras muestran sentido y prioridad, aria-sort solo para el criterio principal. Ocultar una columna elimina solo su criterio; los demás permanecen. Si no quedan criterios, orden ascendente por símbolo implícito. Cambio de vista recupera criterios propios. No hay persistencia entre recargas (E).
- Comparador independiente `history_sort.js`: claves visibles y ordenables del catálogo, valores brutos numéricos/texto/fechas ISO (incluida hora, zona y fracción inferior al milisegundo); N/D al final de cada criterio en ambos sentidos, cero válido, dos ausencias permiten comparar el criterio siguiente, desempate final por símbolo e identificador. Los criterios posteriores solo resuelven empates del anterior, no ordenan toda la tabla de nuevo. No cambia datos, resumen, motor, SQL ni configuración ejecutable; sin dependencia externa ni Node.js en ejecución.
- Pruebas específicas ENVY 99 passed, 2 warnings (17.04s); regresión **767 passed, 25 warnings, 26 subtests passed in 36.08s**. Dos casos nuevos de renderizado para usuario normal/admin; mismas 25 advertencias conocidas que en B. Seis pruebas JavaScript con Node.js superadas en ChatGPT, más simulación de interfaz con dos tandas; Node.js no disponible en ENVY, no se instala. git diff --check correcto y cuatro archivos funcionales previstos.
- Validación funcional real (europa, tanda 3): nueve comprobaciones correctas. (1) Diálogo y criterio inicial. (2) ESTADO ascendente, DIST. SL ascendente, RENT. descendente: ELE, IBE, ACS, ACX, AENA, SAN; prioridades visibles 1, 2, 3 y resumen +53,25 % inalterado. (3) Subir RENT. a prioridad 2: ACS, IBE, ELE, ACX, AENA, SAN. (4) Clic en RENT. descendente desactiva solo ese criterio y renumera. (5) Mayús+clic añade RENT. ascendente; consulta del responsable aclarada: si el primer criterio no tiene empates, el segundo no cambia el orden; ESTADO y RENT. funcionan correctamente, no hay incidencia. (6) Ocultar DIST. SL elimina su criterio y conserva ESTADO/RENT. (7) Vistas recuperan sentidos y prioridades propios, Evaluación con SHARPE ascendente. (8) STOP LOSS asc/desc invierte los cinco valores disponibles y SAN permanece al final (N/D). (9) Cancelación y restauración por símbolo correctas. Comprobaciones visuales centradas en tanda 3, no ejecución nueva.
- Siguiente paso previsto en ese momento: HIST-02.3.D (aplazado posteriormente por decisión del responsable) (filtros por columna conforme al catálogo: selección de valores, rangos numéricos/fechas y dirección, combinables; contador visible/total, limpiar filtros, resumen completo fijo, sin modificar historial ni confundir N/D con cero). E persistencia de preferencias por usuario/vista; filtros temporales de sesión. HIST-02.4/5 mantienen alcance. No intervenir en TradingCorePro durante piloto de juan previsto el 28/12/2026 a las 23:00 Europe/Madrid.

## HIST-02.3.B - Personalización de columnas validada en ENVY (27/12/2026)

- Rama feature/hist-02; HIST-02.3.A consolidado y sincronizado en `6364628` (HEAD y origin/feature/hist-02 confirmados antes de B); main permanece en `85f5d4a`. ZIP de referencia verificado: `63646288c561240b93a1fb59a6f621804b794d1c`. Parche B aplicado sobre dos archivos previstos, `_tab_historial.html` y `tests/web/test_csv_export_help.py`; formato correcto con cr-at-eol. B consolidado posteriormente en `6e82aac`. Sin intervención en TradingCorePro ni en stashes.
- Botón Columnas y diálogo de edición por vista, con selección de las 18 columnas del catálogo agrupadas por categoría y lista de orden (Subir/Bajar), restablecimiento de selección inicial, Aplicar y Cancelar. Símbolo siempre visible y primero; gráfico opcional con acceso alternativo desde detalle. Cambios globales para todas las tandas de la vista, incluido encabezado y resumen; sin modificar filas, valores brutos, SQL, motor ni configuración ejecutable. Controles sin atributo name.
- Preferencias temporales independientes por vista en memoria de página; borrador separado de selección aplicada. Reutiliza el catálogo y las selecciones iniciales; no añade datos fundamentales ni persistencia. Conserva la ordenación simple de cada tabla al aplicar columnas si la clave sigue visible; si se oculta la clave ordenada, vuelve a símbolo ascendente. Cambiar de vista sigue reiniciando la ordenación por símbolo hasta C. E abordará persistencia por usuario/vista.
- Pruebas ENVY: específicas 97 passed, 2 warnings (18.98s); regresión **765 passed, 25 warnings, 26 subtests passed in 32.63s**. Dos casos nuevos de renderizado para usuario normal y admin, mismas advertencias conocidas que en A. git diff --check correcto y solo dos archivos funcionales modificados.
- Validación funcional real (europa, tanda 3): seis comprobaciones confirmadas. (1) Visibilidad y orden personalizados (Dist. SL y Stop Loss desplazados, Gráfico oculto), seis activos y resumen +53,25 % alineado. (2) Independencia entre vistas al alternarlas. (3) Ocultar Rent. con ordenación descendente activa recupera símbolo ascendente. (4) Restablecer las 11 columnas originales de Seguimiento deja Evaluación inalterada. (5) Detalle SQL y gráfico de SAN.MC siguen accesibles con Gráfico oculto. (6) Cancelar descarta el borrador y conserva la selección aplicada. Mejora estética opcional no implementada: reducir espacio vertical del diálogo.
- Siguiente paso en ese momento: C, tras consolidar B en `6e82aac` (HIST-02.3.C) (ordenación múltiple con prioridades, ascendente/descendente/desactivada, restauración por símbolo, N/D al final y desempate determinista); mantener independencia de vistas, visibilidad, estado de filtros futuro y resumen completo. D y E pendientes. HIST-02.4/5 mantienen alcance. No intervenir en TradingCorePro durante el piloto de juan previsto el 28/12/2026 a las 23:00 Europe/Madrid.

## HIST-02.3.A - Catálogo común y dos vistas validadas en ENVY (27/12/2026)

- Rama feature/hist-02, referencia documental `ec9347f` (HEAD y origin/feature/hist-02 confirmados antes del desarrollo), main permanece en `85f5d4a`. Código de referencia ZIP `32f7fb5`; ec9347f modifica solo documentación. Dos parches funcionales aplicados: cuatro archivos existentes modificados y dos nuevos, todos previstos. git diff --check correcto con cr-at-eol; cambios pendientes de consolidar. No intervenir en TradingCorePro ni modificar stashes.
- `history_columns.py`: catálogo de 18 columnas con claves estables, categorías, tipo, unidad, origen, formato, capacidades de ordenación/filtrado y claves de resumen cuando procede. Dos selecciones predefinidas (tracking y evaluation), una proyección por activo sobre `asset_summary` y estado final, sin reconstrucción ni escrituras SQL. Valores brutos separados de dirección y presentación; N/D distinto de cero; distancia SL mediante final_positions, protecciones múltiples conservadas individualmente (no inventar un SL representativo para ordenar). Estado legado identificado como no acreditado.
- `main_bp.py` enriquece una sola fila por activo y proporciona catálogo/vistas a `_tab_historial.html`: selector global inicial Seguimiento de activos, una tabla por tanda, celdas compartidas visibles/ocultas por clave; cambio de vista reinicia orden por símbolo. Conserva ordenación simple, N/D al final y desempate por símbolo, resumen fijo de toda la tanda, detalle, gráfico y acciones/exportaciones. Incluye flechas de MOM/EMA-MOM según variación no redondeada, SL/distancia en columnas separadas y Cerradas con explicación de PF/Win Rate sin cierres. B, C, D y E pendientes: no hay todavía personalización, ordenación múltiple, filtros ni preferencias persistentes.
- Pruebas ENVY: catálogo/resumen/detalle/contratos 28 passed, 26 subtests; integración 107 passed, 2 warnings; regresión **763 passed, 25 warnings, 26 subtests passed in 31.52s**, nueve pruebas nuevas respecto a 754, mismas 25 advertencias conocidas (posiciones abiertas, capital/margen insuficiente y FutureWarning de gráfico).
- Validación visual real tras reiniciar BacktestWeb ENVY: usuario europa, tanda 3 con seis activos, MOM/EMA-MOM y cierres coincidentes con SQL, direcciones correctas, cinco posiciones abiertas con unidades, SL/distancia y SAN.MC fuera del mercado con SL N/D. Captura de Seguimiento ordenada por último cambio; captura de Evaluación confirma orden alfabético al cambiar de vista, resumen retorno +53,25 %, B&H +83,13 %, diferencia -29,88 pp, 50 cerradas, cinco abiertas y Win Rate ponderado 46 %. El responsable confirma retorno a Seguimiento, tanda 2 anterior con MOM/EMA-MOM N/D sin perder datos, detalle y apertura independiente de gráfico. Ambas vistas aprobadas. Observación preexistente: título del aviso amarillo «Activos omitidos en la ejecución» también se usa para incidencias de caché en activos procesados; propuesta de corrección solo textual, pendiente de decisión, no aplicada.
- HIST-02.3.A validado funcionalmente y consolidado en `6364628`; siguiente paso en ese momento HIST-02.3.B: selección/visibilidad/orden de columnas por vista conservando símbolo, accesos, catálogo extensible, datos brutos y resumen completo. Preferencias persistentes quedan en E. HIST-02.4/5 y piloto SCHED-03.C de juan en TradingCorePro (28/12/2026 23:00 Europe/Madrid) mantienen alcance, sin despliegue.

## HIST-02.3 - Ampliación funcional y extensibilidad aprobadas (27/12/2026)

- HIST-02.2 consolidado en `32f7fb5`, rama feature/hist-02, push a origin/feature/hist-02 confirmado, árbol limpio y rama sincronizada. main permanece en `85f5d4a`. ZIP TradingCore_32f7fb5.zip verificado por comentario git archive: 32f7fb59e0e40afd85cd188baf09db9123c62139. Referencia ENVY: 754 passed, 25 warnings, 26 subtests; tanda 3 de europa, 6/6 indicadores acreditados y SAN.MC coherente con gráfico. No se repiten pruebas por esta decisión documental; sin cambios funcionales ni intervención en TradingCorePro.
- El responsable aprueba ampliar HIST-02.3: dos vistas predefinidas (Seguimiento de activos y Evaluación de estrategias), personalizables sobre el mismo historial y catálogo común. Dividir en HIST-02.3.A (modelo de datos común, catálogo ampliable y vistas), B (selección, visibilidad y orden de columnas), C (ordenación múltiple con prioridades y desactivación individual), D (filtros individuales y combinados por columna) y E (preferencias por usuario/vista, restauración y validación). Mantener símbolo identificable, detalle y gráfico accesibles, resumen fijo y las prestaciones de HIST-01. Preferencia inicial propuesta: Seguimiento.
- Catálogo de columnas por categorías técnica, operativa y evaluación; identificación estable, etiqueta, tipo, unidad, origen acreditado, formato, capacidades de ordenación y filtros. Ambas vistas podrán personalizarse con columnas de cualquiera de estas categorías. Mantener el valor bruto separado del formato (incluidas direcciones MOM/EMA-MOM), cero distinto de N/D y criterio de orden determinista. Ordenación rápida ascendente/descendente/desactivada, niveles de prioridad explícitos y restauración del orden por símbolo; valorar Mayús+clic como acceso rápido adicional. Filtros de selección de valores, rangos numéricos, fechas y dirección según tipo, combinables entre columnas; contador visible/total, limpiar filtros y preservar sin ambigüedad el resumen de la tanda completa. La eventual presentación de un resumen filtrado separado se decidirá más adelante.
- Preferencias persistentes independientes por usuario y vista: columnas visibles, su orden y prioridades de ordenación; filtro temporal de sesión con limpieza explícita para evitar ocultar activos inadvertidamente. No mezclar preferencias de interfaz con configuración ejecutable, importación de estrategias, Scheduler, resultados SQL ni consentimiento de retención. Verificar permisos de usuario/admin y conservación de funciones existentes. No es requisito incorporar una biblioteca externa de tablas o modificar el esquema SQL.
- Preparar extensibilidad a datos fundamentales futuros (EPS, LTM EPS, variación LTM EPS, PER, PER M5Y, margen de seguridad, Full Ratio, trazabilidad); no añadir columnas fundamentales sin fuentes acreditadas ni implementar su persistencia en HIST-02.3. Reutilizar definiciones y unidades ya acordadas en FUND-01A, respetar disponibilidad en fecha analizada, fiscal_date/reported_date, vigencia, suficiencia, continuidad y prevención de look-ahead. Diferenciar original y reconstrucción, no rellenar históricos con fundamentales actuales. Estudiar su disponibilidad independiente del filtro fundamental en la futura línea correspondiente. Coordinar con FUND-02 y CARTERA-02 sin alterar sus IDs, prioridades ni fórmulas.
- Siguiente paso: HIST-02.3.A en ENVY, revisar el código de la tabla y diseñar el catálogo y proyección común antes de modificar; pruebas y cambios pequeños, documentar cada incremento significativo. HIST-02.4/5 mantienen su alcance. TradingCorePro sin intervención durante el piloto pendiente de juan el lunes 28/12/2026 a las 23:00 Europe/Madrid.

## HIST-02.2 - Persistencia técnica validada en ENVY (26/12/2026)

- Rama `feature/hist-02`, base documental `85f5d4a` (HEAD, main, origin/main y origin/HEAD confirmados). HIST-02.1 documentado, aprobado y sincronizado. Tres parches funcionales aplicados sobre el código del ZIP `9ee60ac`: contrato, integración del runner y persistencia/lectura SQL; 16 archivos modificados y dos nuevos, todos previstos. git diff --check correcto con cr-at-eol, cambios funcionales aún pendientes de commit. Dos stashes WIP conservados; no se ha intervenido en TradingCorePro.
- Nuevo módulo `trading_engine/core/history_indicators.py`: contrato `_history_indicators` esquema 1, con as_of, periodos efectivos, momentum, momentum_ema, momentum_change_pp, momentum_ema_change_pp y momentum_difference_pp. Captura informativa después del backtest sobre Close de la estrategia, con las funciones causales existentes, incluso si Momentum no participa en las señales. Valores no finitos o sin cobertura son null; cero válido, sin redondeo ni búsqueda de una vela anterior válida saltando huecos. No se altera cálculos de señales, filtros, calentamiento, cierre nativo ni contratos previos.
- Runner transporta indicadores por activo vía DataFrame.attrs; Backtest.py y DBStore los guardan en params_tecnicos dentro de la transacción existente con fecha coincidente con _execution_state y periodos efectivos en la configuración histórica. No hay migración SQL. Si la serie no es acreditable, se registra aviso y se conservan resultados económicos sin la instantánea técnica; un contrato suministrado inválido o desalineado no se publica. history_summary recupera únicamente la instantánea validada y alineada; N/D si no consta. La clave no es configuración ejecutable y queda excluida de formularios, importación de ficheros, recuperación de parámetros, regeneración y CSV global. No se reconstruyen ni modifican históricos antiguos.
- Validación ENVY: contrato 6 passed, 26 subtests; motor 46 passed, 17 warnings, 26 subtests; persistencia/integración 138 passed, 8 warnings, 26 subtests; regresión general **754 passed, 25 warnings, 26 subtests passed in 34.06s** (14 pruebas nuevas respecto a 740; tres advertencias adicionales compatibles con los nuevos casos de posiciones abiertas, sin confirmar el desglose completo de la regresión). Pruebas con datos sintéticos y fronteras externas simuladas, incluida la ruta común del Scheduler.
- Validación real en ENVY: BacktestWeb reiniciado con start_web.bat en 127.0.0.1:5001 tras detenerlo; usuario europa con Momentum y correo desactivados, retención automática no autorizada. Tanda manual 3, seis activos, IDs 85094 a 85099: ACS.MC, ACX.MC, AENA.MC, ELE.MC, IBE.MC y SAN.MC. Consulta PostgreSQL local en transacción solo lectura: 6/6 instantáneas técnicas y métricas válidas, 6/6 fechas coincidentes con _execution_state (2026-12-24T00:00:00), periodos efectivos 14/9; valores de MOM y EMA-MOM disponibles en todos con momentum_active=False. SAN.MC: cierre 10,74, MOM 0,939850 %, EMA-MOM -2,395822 %, diferencia +3,335672 pp; el responsable confirma igualdad de cierre/MOM/EMA-MOM con gráfico en última vela. No se han comprobado visualmente los otros cinco gráficos ni una ejecución automática real con el nuevo código.
- HIST-02.2 funcionalmente validado en ENVY; pendiente consolidación Git autorizada. Siguiente incremento HIST-02.3: dos vistas del mismo historial, selector global y preferencia por usuario, ordenación, resumen fijo, detalle y gráfico; conservar métricas y aclarar Cerradas/PF/Win Rate. HIST-02.4 ampliará la comparación al regenerar gráficos (incluidas discrepancias y datos históricos revisados), verificará integración real manual/Scheduler y coherencia de las vistas. HIST-02.5 regresión, documentación y despliegue solo con autorización, tras piloto pendiente SCHED-03.C de juan el 28/12/2026 a las 23:00 Europe/Madrid. No intervenir en TradingCorePro.

## HIST-02.1 - Diagnóstico concluido y diseño aprobado (26/12/2026)

- ENVY: rama main, HEAD, origin/main y origin/HEAD confirmados en `9ee60ac`, árbol limpio. Dos stashes WIP conservados (cambios locales inesperados tras handoff y rutas scheduler). ZIP TradingCore_9ee60ac.zip verificado por comentario de git archive: 9ee60ac34573d2274ba4322fdbcb8439f63b9675. La línea base sigue siendo 740 passed, 22 warnings: el responsable decide no repetir la regresión al inicio por árbol limpio y cambios posteriores exclusivamente documentales.
- Diagnóstico estático: `estrategia_system.py` calcula MOM y EMA-MOM con Momentum activo; `routes/graph_render.py` los calcula siempre en el panel nativo, sobre Close y con los periodos efectivos, utilizando las mismas funciones causales `momentum_roc` y `momentum_ema` de `Filtro_Momentum.py`. `Logica_Trading.py` ya obtiene valores, diferencia y variaciones para contextos de eventos, pero no acredita la última vela de cada backtest.
- `Backtest_Runner.py` captura `_execution_state` (as_of, last_close, posiciones, unidades, SL, señales pendientes) y `_history_metrics` por símbolo; `Backtest.py` y DBStore guardan ambos en params_tecnicos dentro de la transacción de tanda. Manual y Scheduler comparten esta ruta. El resumen SQL y el detalle ya permiten recuperar métricas y estado; `history_detail.py` calcula distancia al SL como 100 * (último cierre - SL) / último cierre. Cero operaciones cerradas y PF/Win Rate N/D son correctos; no modificar estas métricas.
- Diseño aprobado por el responsable: incorporar una instantánea técnica independiente `_history_indicators`, esquema 1, con fecha de referencia, periodos efectivos, MOM, EMA-MOM, sus variaciones respecto a la vela inmediatamente anterior y diferencia MOM menos EMA-MOM (pp), capturada al terminar el backtest por activo. Reutilizar las funciones actuales y las velas procesadas, con o sin Momentum activo; preservar los dos contratos existentes, no duplicar last_close/posiciones/SL, no cambiar reglas de trading ni warm-up, no añadir migración SQL. Ausencias/no finitos como null, cero como valor válido; no reconstruir instantáneas de tandas antiguas.
- El gráfico se regenera bajo demanda con datos disponibles en la consulta y ya contrasta métricas, diario y estado final. Ampliar en HIST-02.4 la comprobación de indicadores acreditados, avisando si difieren y sin reescribir históricos. Para HIST-02.2, verificar fecha y alineación de última vela, periodos, datos insuficientes, activación/desactivación, igualdad numérica con gráficos, aislamiento por activo, serialización/validación y exclusión de la nueva clave de configuración ejecutable e importaciones/exportaciones de parámetros. Preservar transacción SQL y flujo común manual/Scheduler.
- HIST-02.1 concluido como diagnóstico de solo lectura y diseño aprobado, sin cambios de código ni nuevas pruebas; igualdad numérica y persistencia aún pendientes de validación. Próximo paso: HIST-02.2 en ENVY, cambios localizados y pruebas específicas/general. Actualizar ARCHITECTURE.md cuando el contrato se materialice. No intervenir en TradingCorePro, no activar otros usuarios ni ejecutar manualmente el Scheduler de producción durante el piloto de juan previsto el 28/12/2026 a las 23:00 Europe/Madrid.

## HIST-02 - Decisión funcional y continuidad (26/12/2026)

- ENVY: main y origin/main en `e974ad3`, árbol limpio, según salida de Git del responsable. Dos stashes WIP conservados (cambios locales inesperados tras handoff y rutas scheduler). No se ha comprobado nuevamente Git en TradingCorePro; referencia funcional desplegada `25383e7`. Documentación recibida en ZIP actualizado.
- Se acuerda HIST-02 como siguiente desarrollo prioritario en ENVY, en paralelo a la espera del piloto SCHED-03.C. No modificar TradingCorePro ni activar otros usuarios; sigue pendiente la ejecución automática de juan el lunes 28/12/2026 a las 23:00 Europe/Madrid y su validación SQL, velas, estado, retención y correo.
- El responsable confirma que los ceros de operaciones cerradas y N/D de PF/Win Rate de la tanda 63 se explican por posiciones no cerradas. No se abre incidencia por esos valores. Mantener métricas y aclarar su significado.
- Aprobadas dos vistas del mismo historial: seguimiento (cierre, MOM, EMA-MOM, dirección, diferencia, rentabilidad, último cambio, posición/unidades, SL, distancia SL y gráfico) y evaluación (métricas actuales de rentabilidad y riesgo, B&H, PF, Win Rate y Cerradas). Conservar resumen, detalle, gráfico y ordenación; selector global y preferencia por usuario, seguimiento como valor inicial propuesto.
- Revisar primero el código y contrato de instantáneas de HIST-01. ARCHITECTURE.md indica cálculo de MOM en estrategia cuando está activo; comprobar disponibilidad real en ambos modos y persistencia de última vela, fecha, periodos y variaciones. No asumir cálculo universal, ni modificar reglas de trading, ni reconstruir históricos sin evidencia. Manual y Scheduler deben compartir el contrato; históricos sin información acreditada mantienen N/D.
- El responsable confirma que MOM y EMA-MOM aparecen siempre en los graficos. Investigar y priorizar la reutilizacion del mecanismo existente, verificando el momento del calculo, los periodos, la ultima vela y su disponibilidad antes de persistir en SQL. Garantizar coherencia entre historial y grafico.
- Plan HIST-02.1 a HIST-02.5 en ROADMAP.md: diagnóstico, persistencia, vistas, integración y validación/despliegue. CARTERA-01/02, DATOS-01, WARM-01, FUND-02 y SQL-01 permanecen pendientes con prioridad flexible y seguridad transversal.
- Estado: decisión y planificación, sin cambios de código ni nuevas pruebas. Siguiente conversación: HIST-02 — Historial SQL: seguimiento de activos y evaluación de estrategias. Comprobar Git, stashes y regresión, obtener código vigente y comenzar HIST-02.1. Actualizar arquitectura solo al concretar cambios de contrato. Despliegue posterior sujeto a validación y autorización.

## SCHED-03.C - Despliegue y arranque del Scheduler en TradingCorePro (26/12/2026)

- SCHED-03.A consolidado en `25383e7`; integración fast-forward en main y push autorizados. ENVY, GitHub y TradingCorePro sincronizados en ese commit funcional. El responsable decide conservar europa como usuario de pruebas en ENVY con su configuración y tandas 1/2; no restaurar ni eliminar. Tarea antigua Backtest Disabled en ENVY.
- Despliegue autorizado en TradingCorePro: main de `756ac58` a `25383e7`, fast-forward de 11 commits, 25 archivos, sin migración SQL ni conflictos. Lanzadores locales start_scheduler_unattended.ps1 y start_web_unattended.ps1 conservados; no se modificaron stashes. BacktestWeb detenido temporalmente; PostgreSQL permaneció operativo. Respaldo preventivo en C:\TradingCore\backups (patrón trading_db_pre_25383e7_<fecha>.dump), pg_dump y lectura con pg_restore confirmados por el responsable; nombre exacto/tamaño no comunicados, sin restauración de prueba.
- Validación: ENVY 740 passed, 22 warnings in 33.03s; TradingCorePro 739 passed, 1 skipped, 22 warnings (omisión compatible con la ya justificada en HIST-01 por configuración de conexión). BacktestWeb reiniciado mediante tarea existente, Running y HTTP 200 en su dirección Tailscale, puerto 5000; no escucha en loopback. La recarga Ctrl+F5 mostró el nuevo interruptor Scheduler activo.
- SCHED-03.A transporte real validado: fichero setup_mail.env configurado localmente y excluido por .gitignore; permisos Windows restringidos, tarea ejecutada como su cuenta habitual. Se sustituyó la cuenta remitente inicial por una cuenta Gmail dedicada de TradingCorePro, con verificación en dos pasos y contraseña de aplicación. TLS y autenticación confirmados; envío real de prueba autorizado a la propia cuenta, send_email devolvió True y recepción confirmada. Credenciales y direcciones privadas no se registran en Git. La recepción del informe automático en el destinatario definitivo de juan aún está pendiente.
- El responsable decide mantener la retención actual autorizada de juan y su límite existente, con numeración e historial comunes; se podrán eliminar tandas que excedan el límite tras guardar una nueva. Desde BacktestWeb se habilitaron Scheduler activo y Enviar Mail para juan, persistencia de ambos tras recargar confirmada. Se acordó mantener estrategia, destinatario y activos existentes (1d, close_close, EMA v3, stop base 0.99; SAN.MC/ACS.MC/TEF.MC/AENA.MC); no se lanzó backtest manual ni se modificaron otras cuentas. Verificación --estado: único job de usuario backtest_juan, L-V 23:00 Europe/Madrid.
- Arranque autorizado: tarea existente TradingCore_BacktestScheduler habilitada y Running; estado JSON running, started_at 2026-12-26T18:39:07Z. Jobs: _refresh_jobs (cada seis horas, interno) y backtest_juan. Próxima ejecución de juan confirmada por JSON: 2026-12-28 23:00:00+01:00. No se usó --ahora. Scheduler sigue en ejecución desatendida; BacktestWeb operativo. No se ha ejecutado todavía un backtest programado real en TradingCorePro.
- Siguiente paso: tras el disparo del lunes 28/12 a las 23:00, comprobar estado de juan, fecha efectiva/velas, resultados y tanda SQL, límite de retención aplicado si procede, log y mail_status=sent, y confirmar recepción del informe en el destinatario existente. Evitar backtests manuales concurrentes durante el piloto. Solo juan habilitado; no habilitar otros usuarios ni intervalos sin validación/autorización. Festivos no contemplados por calendario universal, semanal/mensual, recuperación avanzada y ampliaciones de correo pendientes. Actualizar handoff con el resultado antes de cerrar SCHED-03.C.


## SCHED-03.A - Transporte SMTP validado en pruebas y cambio de piloto (25/12/2026)

- Rama feature/sched-02-a. Corrección EMA y validación puntual 1d consolidadas en `f940dd5`. Árbol limpio antes de SCHED-03.A. Se mantienen los resultados del piloto ENVY (tandas 1 y 2 de europa); su configuración temporal sigue pendiente de restauración. En ENVY no existe la tarea TradingCore_BacktestScheduler: la antigua tarea Backtest está Disabled. ENVY no permanece encendido continuamente; el responsable decide trasladar el disparo real por horario al servidor, con juan en diario y correo habilitado.
- Diagnóstico de solo lectura TradingCorePro: main en `756ac58`, behind 2 respecto a la referencia remota local; sin modificaciones versionadas. Lanzadores locales start_scheduler_unattended.ps1 y start_web_unattended.ps1 no versionados conservados. PostgreSQL localhost:5433/trading_db. juan ya tiene 1d, close_close, EMA v3, stop base 0.99, SAN.MC/ACS.MC/TEF.MC/AENA.MC, filtro fundamental desactivado; destinatario configurado (no mostrado), correo desactivado y retención autorizada. Preservar estrategia y activos; decidir expresamente la retención del piloto antes de ejecutar, recomendado desactivarla temporalmente. No copiar datos desde ENVY.
- SMTP en TradingCorePro: ausentes setup_mail.env y GMAIL_USER/GMAIL_PASS del entorno del proceso consultado. No se conectó a Gmail ni se enviaron correos. Configurar credenciales exclusivamente fuera del repositorio y verificar bajo el usuario de ejecución de la tarea. No exponer claves ni destinatarios en documentación, ZIP o chat.
- SCHED-03.A: `utils_mail.send_email` devuelve True solo si SMTP acepta todos los destinatarios; falta de credenciales/destinatarios, rechazo parcial/completo, error de transporte o autenticación devuelven False. TLS con verificación de certificado y timeout 20 s por operación; sin reintentos automáticos. Fallo de QUIT tras aceptación no invalida el resultado. No equivale a confirmación de recepción en buzón. Informe de texto existente sin rediseño.
- Backtest conserva resultados ya publicados antes del correo y registra aceptación o fallo sin falso éxito. Scheduler añade mail_status al JSON existente (not_requested, pending, sent, error, not_sent); ciclo con resultados y correo no confirmado queda partial con last_error informativo, sin borrar ni repetir la tanda. Error sin resultados sigue siendo error. No hay migración SQL ni cambios en cálculos.
- ENVY: parche de cinco archivos, git diff --check sin errores; 53 passed, 6 warnings in 5.42s (posiciones abiertas); regresión **740 passed, 22 warnings**, +11 pruebas (+9 SMTP, +2 integración) y +2 advertencias esperadas de posiciones abiertas en los casos añadidos. Transporte e integración simulados, sin correo real. Corrección y documentación pendientes de commit autorizado.
- Siguiente paso: consolidar SCHED-03.A; restaurar configuración original de europa en ENVY conservando ambas tandas; preparar integración en main y push con autorización. Desplegar en TradingCorePro con comprobaciones y respaldo existentes, preservar lanzadores/stashes, configurar SMTP de forma privada, verificar preferencias de juan y que solo él quede habilitado. Prueba real de correo y arranque de tarea siempre con autorización; pilotar disparo 1d en sesión bursátil válida y revisar SQL, estado, log y recepción. Otros usuarios/intervalos, calendario de festivos y mejoras aplazadas permanecen pendientes. No se ha modificado ni desplegado TradingCorePro.


## SCHED - Piloto diario puntual ENVY validado y corrección EMA (25/12/2026)

- Rama feature/sched-02-a, ajustes operativos consolidados en `997a607` (727 passed, 20 warnings). Corrección EMA validada localmente, todavía sin commit. Sin push, despliegue ni intervención en TradingCorePro (`756ac58`).
- PostgreSQL ENVY localhost:5433/trading_db. Los 14 usuarios tenían Scheduler deshabilitado. Autorización para configuración temporal de europa, inicialmente sin configuración, activos ni resultados; copia local de su estado original `TradingCore_piloto_europa_20261225_202352.json` en Downloads, fuera del repositorio. Único usuario habilitado: europa, 1d, AENA.MC/ACS.MC/ACX.MC, desde 2025-01-01, Close/Open, EMA v3 5/30, cruces alcista/bajista, capital simulado 10000, comisión 0.001, sin correo, retención ni filtro fundamental. --estado confirmó un job L-V 23:00.
- Piloto autorizado antes de las 23:00 del 25/12: corte 24/12/2026 23:00 Madrid (sesión abreviada BME, festivo el 25). Tres cachés del 22/12 actualizadas y vela objetivo verificada en Yahoo Finance, 1521 registros. Primer intento sin resultados: stop base omitido en la configuración de prueba (valor 0 inválido); estado error y proceso detenido. Se corrigió a 0.15; consulta SQL confirmó cero resultados previos. Los siguientes intentos reutilizaron caché sin descarga.
- Segundo intento: tanda SQL 1 con tres resultados, fecha final 24/12/2026, 0 trades, 0.37 s. Se detectó pérdida de condiciones EMA v3: flags presentes en configuración del usuario, ausentes en historial; prueba aislada confirmó que la segunda asignación desactivaba ambos cruces por la extracción escalar que omite diccionarios EMA.
- Corrección localizada: `configuracion.py` conserva los campos escalares ema_v2_/ema_v3_ de la versión efectiva en la configuración retornada, para segunda asignación e historial; no modifica lógica de señales ni motor. `test_motor01_scheduler_flow.py`: cobertura del flujo con señales y roles EMA v3, y dos casos de ida/vuelta v2/v3 con condiciones, umbrales, roles y parámetros temporales. Pruebas específicas superadas; regresión 729 passed, 20 warnings (mismas advertencias).
- Tercer intento (20:39 del 25/12, 0.73 s): 3/3 resultados, una transacción SQL, tanda 2, cierre efectivo 24/12/2026, flags EMA presentes y activos. Consulta SQL: ACS.MC 5 cierres/96 registros de diario; ACX.MC 9/90; AENA.MC 12/107; cada activo conserva una posición abierta. Total 26 cierres, 293 registros de diario (no equivalen a 293 cierres), tres posiciones abiertas. Advertencias de posiciones abiertas esperadas. Tanda 1 queda como evidencia de configuración incompleta, no válida para evaluar estrategia. Ambas tandas conservadas, 6 resultados; sin correo real ni retención.
- Estado final Scheduler stopped, europa ok, sin fichero PID. Piloto real puntual 1d y persistencia validados; disparo real por horario en modo continuo y funcionamiento de tarea Windows siguen pendientes. europa mantiene configuración temporal habilitada, con proceso detenido, para validación posterior autorizada; restaurar estado original al terminar sin borrar historial sin autorización. No activar otros usuarios, ni correo ni producción. Festivos, semanal/mensual, SMTP y exclusión con ejecución real concurrente de BacktestWeb no quedan validados.
- Siguiente paso: consolidar corrección EMA y documentación con autorización; después acordar piloto de disparo horario en ENVY, en sesión válida, sin correo ni retención ni backtests manuales simultáneos. Restaurar configuración temporal al finalizar. Despliegue y piloto TradingCorePro por separado con autorización.

## SCHED - Ajustes operativos mínimos validados; pendiente piloto ENVY (24/12/2026)

- Rama feature/sched-02-a; referencia funcional ZIP `7c32b65` y alcance simplificado consolidado posteriormente. Dos parches funcionales aplicados en ENVY, 12 archivos modificados/nuevos previstos y git diff --check sin errores. Sin commit funcional todavía.
- SCHED-02.B y mínimo SCHED-03.B: horario diario L-V 23:00 Europe/Madrid y etiqueta web común. Fin efectivo diario calculado para el último corte L-V alcanzado (antes del corte o fin de semana, día hábil anterior); no utiliza fecha final histórica guardada. No modifica la fecha inicial ni la configuración persistente; no altera backtest manual ni programación semanal/mensual/intradiaria.
- Caché diaria: comprobar fecha objetivo, vela OHLCV utilizable y escritura posterior al corte. Si falta o es previa al corte, actualizar; se acepta una descarga de igual cobertura/fechas del cierre, sin perder histórico. Ante descarga fallida, sin vela válida o degradada, conservar caché y omitir el activo; continuar con otros, registrar incidencia y última fecha disponible. La hora y mtime son criterios operativos, no certificación del cierre del proveedor; no hay calendario universal. El piloto exige mercados con cierre conocido y datos reales verificados.
- Un resultado sin registros o fallo de persistencia no debe marcarse ok (estado error); las omisiones se reflejan como partial con recuento en estado/log existentes. No distinguir origen ni cambiar persistencia/retención común.
- SCHED-02.A.3: bloqueo exclusivo del SO (msvcrt Windows / flock POSIX) en logs/backtest_scheduler.lock para continuo y --ahora de la misma instalación. Fichero permanente; se libera al cerrar descriptor o terminar el proceso, no se elimina. El competidor sale con código 2 sin escribir PID, estado ni logs propios del Scheduler. No garantiza exclusión entre instalaciones ubicadas en rutas distintas, ni sincroniza todo BacktestWeb con cachés; durante piloto no realizar escrituras/backtests manuales concurrentes.
- --ahora usa PID y estado propios, conserva ejecuciones históricas por usuario y limpia PID al terminar. --estado consulta sin escribir estado operativo. Rutas admin mantienen inicio de un único modo, rechazan inmediato con proceso activo y no declaran arranque confirmado por lanzar subproceso. La parada HTTP responde 409 y remite a Windows (según administración acordada), para no matar PID obsoletos. La salida normal de --ahora no acredita éxito de cada usuario: comprobar estado y SQL.
- Validación ENVY: ajustes diarios 36 passed, 4 warnings in 4.52s (posiciones abiertas previstas); regresión intermedia 717 passed, 20 warnings in 31.77s. Exclusión real de dos procesos auxiliares y liberación tras terminación en Linux, pruebas específicas Windows superadas. Regresión final **727 passed, 20 warnings in 40.80s**: mismas advertencias conocidas (posiciones abiertas, rechazo por margen y FutureWarning de gráfico), sin incremento respecto a SCHED-02.A.1.
- Sin descargas reales en las pruebas, sin Scheduler operativo, correo ni intervención en TradingCorePro. Pendiente consolidar los ajustes. Siguiente paso SCHED-03.C: solicitar autorización de piloto ENVY, un usuario 1d con mercados acotados, sin correo ni retención, verificar última vela, histórico SQL, estado y logs, sin solapes manuales. Validar semanal/mensual antes de habilitarlas. Correo real solo tras corrección de confirmación de transporte, configuración SMTP y autorización; despliegue por separado.



## SCHED - Simplificación del alcance y revisión de código (24/12/2026)

- El responsable acuerda historial, numeración y retención comunes para backtests manuales y automáticos; reconoce que ambos cuentan para el límite común cuando exista consentimiento. No se requiere origen de tanda, retención separada ni nuevos estados SQL. Se retiran SCHED-02.A.2/A.4 del alcance inicial; se mantienen sus identificadores históricos. La decisión sustituye el orden anterior.
- ZIP actualizado contrastado: comentario de git archive `7c32b65932bcd87bfea3a0a41a5c09fa791c7a6f`; SCHED-02.A.1 consolidado en `57fa857`, cierre documental `7c32b65`, rama feature/sched-02-a. Línea base 700 passed, 20 warnings. Análisis de solo lectura; no hay nuevas pruebas ni cambios de código.
- Reutilizar DBStore.save_backtest_batch (transacción, rollback, bloqueo de numeración por usuario), historial_retention (consentimiento y límite común), APScheduler secuencial y estado/log JSON. Sin migración SQL.
- Imprescindible: modificar el fin de ejecución automática (hoy si la vela relevante está cerrada, no ayer por defecto ni fin histórico), ajustar horario diario a 23:00 y etiqueta web, revisar caché fresca por mtime que puede conservar una vela parcial/antigua, actualizar y acreditar última vela cerrada disponible sin degradar histórico. Primera prueba 1d y mercados acotados. Semanal/mensual antes de habilitarlas; intradía aplazada.
- Imprescindible: exclusión común de instancias continuo/--ahora (PID actual informativo, ruta admin puede solapar; aprovechar protecciones de tarea/lanzador), tratar DataFrame vacío como no guardado y registrar incidencias en estado/log presentes. Durante piloto no ejecutar backtests manuales u otras escrituras de caché simultáneas. No implementar deduplicación temporal durable ni recuperación avanzada inicialmente.
- Correo: reutilizar informe de texto existente, sin afirmar detección comparativa de novedades. Antes de correo real, corregir utils_mail (falta de credenciales/fallo SMTP no propagado) y falso éxito en Backtest.py; espera acotada, pruebas simuladas, SMTP producción y destinatario autorizado. HTML y recuperación/reintentos avanzados aplazados.
- Siguiente paso: SCHED-02.A.3/B y mínimo SCHED-03.B, R1/R2 de la especificación revisada; cambios pequeños y pruebas pertinentes. Después solicitar permiso para piloto ENVY con un usuario, 1d, sin correo ni retención. SCHED-03.C despliegue/piloto de TradingCorePro por separado y solo con autorización.
- Documentación actualizada en especificación y roadmap. No activar Scheduler, correo ni producción; stashes y datos conservados según último estado conocido. Las notas históricas siguientes conservan decisiones anteriores a esta revisión.


## SCHED-02.A.1 - Activación independiente por usuario validada en ENVY (24/12/2026)

- Rama de desarrollo `feature/sched-02-a`, punto de partida `600f508`, árbol limpio antes de aplicar el parche. Cambios funcionales consolidados en `57fa857`, sin push ni despliegue.
- Incorporado `scheduler_activo` en `usuarios.config_actual` (JSON existente), desactivado si falta o tiene un valor inválido. Activación explícita independiente de `enviar_mail`; sin migración SQL.
- Criterio común en `scheduler_preferences.py`: APScheduler, registro/refresco de jobs, modo `--ahora`, comprobación antes de cada ejecución y jobs previstos en BacktestWeb. Correo programado según preferencia y destinatario no vacío; comportamiento de correo manual no modificado.
- Interruptor en Global; los snapshots no exportan la activación, la carga de ficheros y presets preserva la preferencia del usuario, y la carga desde el historial no modifica el interruptor. No se incorpora como parámetro del motor.
- Parche aplicado en ENVY: diez archivos previstos, `git diff --check` sin errores. Pruebas específicas superadas; regresión general **700 passed, 20 warnings** (línea base 684 passed, 18 warnings).
- Revisión focal de `tests/unit/test_motor01_scheduler_flow.py`: 4 passed, 4 warnings in 4.61s. Cada caso (correo sí/no y ambos modelos de ejecución) emite la advertencia esperada de operaciones abiertas al final del backtest, en Backtest_Runner.py:120. Los dos casos añadidos explican razonablemente el aumento de dos advertencias; no se conserva el resumen de warnings de la regresión general para confirmarlo de forma exhaustiva. No forzar el cierre de posiciones.
- Validación funcional en ENVY (BacktestWeb, puerto 5001): usuario pedro, Scheduler inicialmente desactivado con correo activado y destinatario presente; activación temporal autorizada, persistencia al guardar/recargar y conservación al cargar `PRUEBA_SCHED_02_A_1.json`. Después restaurada y comprobada la preferencia inicial (Scheduler desactivado, correo activado, destinatario sin cambios). Fichero local de prueba generado; no versionar ni borrar sin autorización. No se comparó íntegramente el JSON antes y después.
- Monitorización admin: proceso mostrado como detenido, cero jobs previstos/activos y ejecuciones históricas conservadas. Estado `crashed` y última actualización del 16/11/2026 compatibles con el JSON heredado de SCHED-01.1. Bajo contraste del texto «Sin jobs activos», pendiente de SCHED-03.B.
- No se ejecutó el Scheduler real, ni se enviaron correos reales, ni se intervino en TradingCorePro. Las combinaciones y el aislamiento multiusuario se verificaron con pruebas simuladas. El correo manual real, la ejecución automática real y la validación operativa se mantienen pendientes de autorización.
- SCHED-02.A.1 consolidado. Siguiente paso: iniciar SCHED-02.A.2 (origen de tandas y persistencia de estados). SCHED-02.A.3 (concurrencia y duplicidades) y SCHED-02.A.4 (retención independiente) pendientes; no activar tareas ni desplegar.


## SCHED-02.A - Inicio del desarrollo (24/12/2026)

- SCHED-01.1 cerrado y consolidado en `0dc865d`.
- Creada la rama `feature/sched-02-a` desde dicho commit.
- Subdivisión aprobada:
  - SCHED-02.A.1: activación independiente por usuario.
  - SCHED-02.A.2: origen de tandas y persistencia de estados.
  - SCHED-02.A.3: prevención de duplicidades y concurrencia.
  - SCHED-02.A.4: retención independiente.
- Primer incremento: parámetro `scheduler_activo` en la configuración JSON existente del usuario, desactivado por defecto.
- Mantener independiente el envío de correo y preservar su comportamiento en backtests manuales.
- Evitar que la recuperación de configuraciones históricas o ficheros de estrategia active involuntariamente el Scheduler.
- Utilizar un criterio común de activación en APScheduler y BacktestWeb.
- Línea base ENVY: 684 passed, 18 warnings.
- ZIP 756ac58 válido como referencia funcional.
- Sin cambios de código ni intervención en producción. Scheduler deshabilitado y stashes preservados.
- Continuar en una nueva conversación dedicada a SCHED-02.A.


## SCHED-01.1 - Diagnóstico de TradingCorePro y cierre (24/12/2026)

- SCHED-01.1 completado. Diagnóstico de ENVY y TradingCorePro realizado sin cambios funcionales.
- Tarea `TradingCore_BacktestScheduler` deshabilitada. Arranque de Windows con demora de dos minutos, inicio de sesión Password, privilegios limitados, IgnoreNew, StartWhenAvailable activo, sin límite temporal y sin reinicio automático ante fallo.
- Lanzador `start_scheduler_unattended.ps1` revisado: utiliza el entorno virtual correcto, carga variables de entorno del usuario, comprueba rutas, espera a PostgreSQL, detecta otras instancias del Scheduler y verifica el código de salida. Reutilizarlo y revisar las protecciones necesarias durante SCHED-02/03.
- Ningún proceso activo del Scheduler ni archivo PID detectado. Estado JSON y log heredados del 04/12/2026, preservados.
- Variables TRADINGCORE_DB_PASS y FLASK_SECRET_KEY disponibles en el usuario de ejecución.
- PostgreSQL de producción verificado mediante consulta de solo lectura: trading_db, puerto 5433.
- Producción: 14 usuarios registrados, cuatro programables con el criterio actual, dos diarios y dos semanales. ENVY: 14 usuarios, tres programables, todos semanales.
- Correo: configuración disponible en ENVY, sin envío real. En TradingCorePro no existe setup_mail.env en la ruta utilizada por Backtest.py; GMAIL_USER y GMAIL_PASS ausentes en Process, User y Machine. Resolver en SCHED-03.A antes de autorizar envíos reales.
- Conservar la tarea, los lanzadores, los archivos operativos y los stashes. No aplicar el stash antiguo de rutas Scheduler.
- Línea base ENVY: 684 passed, 18 warnings in 52.52s.
- Producción sin cambios, Scheduler deshabilitado, ningún correo enviado.
- Siguiente incremento: SCHED-02.A — Activación y ejecución controlada. Revisar configuración por usuario, persistencia, identificación del origen de tandas, retención y prevención de duplicidades antes de editar el código.


## SCHED-01.1 - Diagnóstico de ENVY y línea base (24/12/2026)

- ENVY: rama `main`, commit `9138c8c`.
- Especificación funcional y orden de implementación aprobados y consolidados en un commit documental.
- Comparación con el ZIP 756ac58: única diferencia fuera de docs en `.github/workflows/docs.yml`. El ZIP sigue siendo válido como referencia del código funcional.
- Stash de rutas Scheduler revisado íntegramente: cinco archivos, 227 inserciones y 697 eliminaciones. Contiene código antiguo y regresiones potenciales en permisos, gráficos, PID, logging y pruebas. No recuperar; conservar intacto.
- Tarea Windows `Backtest` deshabilitada, perteneciente a la instalación anterior. Inicio interactivo, privilegios limitados, IgnoreNew, sin reinicio automático y límite de 72 horas. Conservar deshabilitada.
- Ningún proceso activo del Scheduler detectado en ENVY.
- Lanzador `run_backtest_scheduler.bat` y entorno virtual disponibles. Lanzador `start_scheduler_unattended.ps1` no localizado en la raíz de ENVY.
- Sin archivo PID. JSON y log persistente del 16/11/2026 conservados; estado running heredado, cinco jobs registrados y siete usuarios con ejecuciones registradas. No representan actividad actual.
- PostgreSQL local inicialmente inaccesible; iniciado correctamente en el puerto 5433 mediante el lanzador existente.
- Consulta SQL de solo lectura: 14 usuarios, tres programables según el criterio actual, todos con temporalidad semanal. Ningún usuario diario programable.
- Archivo de configuración de correo existente, con GMAIL_USER y GMAIL_PASS configurados. Sin mostrar credenciales, conectar con SMTP ni enviar correos.
- Regresión general: **684 passed, 18 warnings in 52.52s**. Sin variación en el número de pruebas ni advertencias respecto a la referencia anterior.
- Sin modificaciones funcionales, aplicación de stashes, activación de tareas, notificaciones ni intervención en TradingCorePro durante el diagnóstico.
- Siguiente paso: diagnóstico de solo lectura de la tarea Scheduler, lanzador desatendido, configuración y estado operativo de TradingCorePro.


## SCHED-01 - Definición funcional aprobada (24/12/2026)

- Aprobados los siete bloques funcionales y el orden de implementación.
- Especificación incorporada en `docs/ESPECIFICACION_FUNCIONAL_SCHED_01.md`.
- Objetivo prioritario: utilización diaria de TradingCore para detectar oportunidades de inversión.
- Activación y correo independientes por usuario, velas cerradas, backtest completo, comparación con ejecuciones automáticas anteriores, informe HTML diario, retención independiente y recuperación sin duplicidades.
- Fundamentales: conservar la implementación existente y aplazar la actualización independiente hasta FUND-07.
- Orden aprobado: SCHED-01.1, SCHED-02.A/B/C y SCHED-03.A/B/C.
- Referencia comunicada: ENVY y GitHub en a01ffd6; TradingCorePro en 756ac58. ZIP disponible correspondiente a 756ac58.
- No se han realizado cambios de código, nuevas pruebas, despliegues, activaciones del Scheduler ni envíos de correo.
- Siguiente paso: SCHED-01.1, diagnóstico de solo lectura de la implementación, stashes, tareas Windows, configuración, permisos y estado operativo.
- El responsable es el único mantenedor del repositorio. Agrupar comprobaciones relacionadas y evitar verificaciones redundantes, preservando los controles de seguridad y concurrencia operativa.


## Prioridades estratégicas acordadas (23/12/2026)

Esta planificación prevalece sobre los órdenes y próximos pasos históricos. Se conservan todos los identificadores, alcances pendientes y evidencias anteriores.

1. SCHED: utilización diaria de TradingCore para detectar oportunidades.
2. CARTERA: evolución hacia selección, seguimiento y gestión de inversiones.
3. DATOS-01, WARM-01 y MOTOR: fiabilidad de backtests.
4. FUND: mejora de la selección fundamental de empresas.
5. SQL: protección y recuperación de información.

MANT y RET permanecen como líneas transversales. Las prioridades son estratégicas, no fases secuenciales obligatorias: se permiten incrementos parciales e intercalados según utilidad, dependencias y riesgos. Adelantar seguridad, recuperación SQL, concurrencia, calidad de datos o causalidad cuando el incremento lo requiera. Revisar prioridades tras cada entrega importante.

**Siguiente incremento: SCHED-01 — Puesta en funcionamiento del Scheduler básico.** Revisar primero código, configuración, tareas Windows, estados, permisos, correo y mecanismos existentes; reutilizar lo validado. Coordinar SCHED-02/03 para ejecución fiable y notificaciones sin duplicados. Concretar requisitos antes de editar; distinguir señales simuladas de operaciones reales. No activar tareas ni enviar correos reales sin autorización. CARTERA-01/02 y demás incrementos se priorizarán según necesidades, sin exigir completar SCHED íntegramente.

Estado comprobado en ENVY el 23/12/2026: main, HEAD y origin/main en `756ac58`, árbol limpio; dos stashes conservados (cambios locales inesperados tras handoff y rutas scheduler). Revisar el stash de rutas scheduler en solo lectura antes de decidir cualquier recuperación. Referencia anterior de pruebas: ENVY 684 superadas, 18 avisos; TradingCorePro 683 superadas, una omitida, 18 avisos. Scheduler de producción deshabilitado según cierre HIST-01; no se ha reconfirmado en esta sesión. No se han ejecutado nuevas pruebas ni modificado código. FUND-02 queda pendiente, sin perder su alcance.


## HIST-01 — Finalizado y desplegado en TradingCorePro (22/12/2026)

- Desarrollo en rama `feature/hist-01` desde `efda212`: seguridad `e6f5bbb`, consultas `a28f9ed`, métricas `be9a411`, listado `5152839`, detalle final `d106f3b`. Fast-forward en main y push a GitHub autorizados y confirmados. ENVY, GitHub y TradingCorePro sincronizados en el commit funcional `d106f3b`; dos stashes de ENVY, stash y lanzadores locales de TradingCorePro preservados.
- Diagnóstico SQL de solo lectura en ENVY: 200 resultados recientes, 34 con modelo explícito; 7.861 eventos, 2.061 con `trade_tag` (520 compras, 516 ventas, 1.025 ACT_SL). Sortino y Expectancy nulos en toda la muestra. No se ha comprobado el emparejamiento individual de operaciones.
- Diseño acordado: tandas compactas desplegables, listado de activos con resumen general visible, modal de detalle con Resumen, Operaciones, Posición final, Diario y Configuración. Gráficos en pestañas independientes del navegador, accesibles desde listado y modal; identificar por activo, tanda y estrategia. Conservar funcionalidades existentes.
- Históricos antiguos: compatibilidad básica, sin reconstrucción ni reescritura. Priorizar nuevos resultados. No confundir agregación de simulaciones independientes con cartera compartida.
- Primer incremento: control de acceso a operaciones, orden determinista y diferenciación de errores de consulta. Tres archivos, seis pruebas nuevas. ENVY: 660 passed, 17 warnings in 26.52s (referencia inicial 654 passed, 17 warnings). Diff comprobado sin errores. Sin migración SQL.
- Optimización SQL consolidada en `a28f9ed`: consulta conjunta de activos, último evento por resultado y exclusión del HTML histórico. ENVY: 660 passed, 17 warnings in 27.12s. Usuario confirma comportamiento visual sin cambios; mejora de tiempo no cuantificada.
- Incremento de métricas aplicado en ENVY sobre `a28f9ed`: instantánea `_history_metrics` esquema 1 por símbolo, capturada antes del redondeo; Sortino y Expectancy (%) en columnas existentes. Los valores no finitos se conservan como null en la instantánea. Resumen legado y estado de ejecución conservados; sin migración ni reconstrucción. ENVY: 666 passed, 18 warnings in 22.24s; advertencia adicional por posición abierta prevista. Tanda 9 usuario 1 (22/12/2026): 34/34 snapshots válidos, 100 operaciones cerradas, 10 abiertas; Sortino y Expectancy SQL coinciden en todos los activos, sin incidencias. No se han auditado independientemente todas las fórmulas nativas. Ver ARCHITECTURE.md.
- Métricas consolidadas en `be9a411`. Resumen HIST-01 aplicado en ENVY, regresión: 669 passed, 18 warnings in 23.54s. Captura de tanda 9 confirma 34 activos, retorno medio +15,46 %, B&H +116,32 %, diferencia -100,86 pp, 21 activos rentables, 100 operaciones cerradas, 10 abiertas y Win Rate ponderado 34 %. Resumen inferior visible; se conservan acciones y enlace a gráfico. La captura no acredita interacción con ordenación, modal ni gráfico. Ajustes de densidad y formato aplicados: 670 passed, 18 warnings in 30.85s. Segunda captura confirma orden alfabético, modelo común, fechas diarias sin hora y resumen fijo. Último ajuste aplicado: SL a dos decimales, último cambio sin hora en fechas diarias, alineado a la derecha y separado de Win Rate. ENVY: 670 passed, 18 warnings in 25.06s. BacktestWeb reiniciado; captura final de tanda 9 y confirmación del usuario acreditan la presentación acordada. Listado visual aprobado y consolidado en ENVY en `5152839`.
- Modal de cinco pestañas preparado sobre `5152839`: resumen de métricas y patrimonio, operaciones agrupadas por tag local al resultado, posición final, diario filtrable y configuración. Las pestañas Operaciones y Diario se cargan bajo demanda; el resumen solo recupera las ventas necesarias para importes realizados. Acceso restringido al propietario/admin, incluido get_strategy_params; parámetros y contexto escapados, gráfico independiente. Sin escrituras SQL, sin regeneración de datos ni cambios de motor.
- ENVY: parche de detalle aplicado; primer pytest interrumpido por nombres de módulos de prueba duplicados. Renombrado `tests/web/test_history_detail_routes.py`; usuario confirma regresión completa sin errores (recuento no comunicado). BacktestWeb reiniciado. Capturas AENA.MC, tanda 9, resultado 85057: retorno +23,37 %, B&H +122,05 %, capital 10.000, patrimonio 12.336,53, PnL realizado 1.650,13, latente bruto 686,40, comisión 0, cuatro cierres, una posición abierta (440 uds., entrada 26,44, cierre 28,00, SL 24,85, valor mercado 12.320, distancia SL 11,24 %). Operaciones: 5 tags, 50 ACT_SL; diario: 59 eventos (5 compras + 4 ventas + 50 ACT_SL), captura de contexto y categorías de configuración. Gráfico abierto en pestaña independiente, aviso de recálculo con contraste coincidente. Esta validación inicial se complementa con las comprobaciones finales siguientes.
- Ajustes aplicados a petición del usuario: Último SL en Operaciones (cerradas: último nivel registrado, abiertas: estado final acreditado), conservar recuento en desplegable. Separación de columnas, fechas sin microsegundos, duraciones compactas, miles con espacio fino y decimal original, fechas e IDs sin salto, contexto en fila a ancho completo y JSON opcional, pestañas visibles al desplazar. Añadido Volver al detalle desde configuración por categorías (mismo activo, pestaña Configuración; no modifica formulario ni lanza backtest). Regresión completa de ENVY confirmada sin errores por el usuario (recuento no comunicado); reinicio de BacktestWeb y comprobaciones visuales finales correctos.
- Validación final de AENA.MC: TC-5 muestra SL 24,85, cambio de BreakEven 22,51 → 24,85; contexto expandido con JSON separado. Regreso desde categorías al mismo activo/pestaña Configuración y filtros Diario (compras/ventas frente a ACT_SL) confirmados por el usuario. ACS.MC: cero operaciones, diario vacío, fuera del mercado. ACX.MC (resultado 85055): dos operaciones cerradas, una rentable; PnL +191,84 y -611,28 = -419,44, patrimonio 9.580,56, cero latente, SL 7,85 y 8,50, duraciones 224 y 7 días; diario de siete eventos, posición fuera. Orden ascendente/descendente de rentabilidad y resumen fijo confirmados.
- Alcance de validación: las pruebas automáticas de acceso, instantánea, resumen y agrupación se incorporaron; usuario confirma regresión general sin errores. No se repitió la carga efectiva de parámetros en el formulario ni las descargas/borrados reales en la sesión visual final; se conservan sus acciones. Sin medición cuantitativa comparativa de velocidad ni reconstrucción de históricos antiguos (decisión funcional). No se requiere repetir backtests previos por cambio de motor.
- Regresión final ENVY: 684 passed, 18 warnings in 25.49s. TradingCorePro: 683 passed, 1 skipped, 18 warnings in 18.13s. Prueba omitida confirmada con ejecución específica `tests/web/test_routes.py::test_database_url_uses_default_connection_values`: se omite si la conexión se configura mediante variables de entorno (1 skipped in 2.26s); no es un fallo.
- Despliegue autorizado: servidor DESKTOP-1A1F26I, `C:\TradingCore\app`, rama main actualizada mediante fast-forward de `efda212` a `d106f3b` (6 commits, 29 archivos), sin conflictos ni migración SQL. Respaldo previo `C:\TradingCore\backups\trading_db_pre_d106f3b_20261222_212527.dump`, 90.769.376 bytes, pg_dump y lectura completa con pg_restore satisfactorios; no se realizó restauración de prueba. Referencia de código anterior: `efda212`. No restaurar el respaldo sobre datos posteriores sin revisión y autorización.
- BacktestWeb detenido y reiniciado mediante tarea `TradingCore_BacktestWeb`, estado Running, puerto 5000, HTTP 200; PID web cambió de 5472 a 5420. PostgreSQL 5433 conserva PID 7412. `TradingCore_BacktestScheduler` Disabled. Lanzadores locales `start_web_unattended.ps1` y `start_scheduler_unattended.ps1` no versionados conservados, stash preexistente intacto. Sin intervención en Scheduler ni restauración SQL.
- Validación funcional TradingCorePro: usuario confirma listado y modal con históricos anteriores. Nuevo backtest AENA.MC, tanda 62, resultado SQL 92410 (fecha registrada 2026-12-22 20:33:21.004507), BASE 1d, Close/Close, posición inicial diagnóstica. Consulta SQL de solo lectura: instantáneas de métricas y estado final válidas, Return +135,24 %, Sortino nativo y SQL 1.706940462215034, Expectancy null en ambos (sin cierres), cero cerradas, una abierta, 114 eventos, una operación agrupada y cero eventos sin agrupar. Captura visual: TC-1 abierta, 840 uds., entrada 11,90, último SL 0,29, 113 ACT_SL, B&H +134,90 %, diferencia +0,34 pp. Es una validación de persistencia y presentación, no una comparación de rentabilidad con la tanda 9 ni recomendación de estrategia.
- HIST-01 cerrado funcionalmente: no quedan bloqueos de despliegue. Límite residual de presentación no bloqueante: encabezado usa plural con una única operación. Sin medición comparativa de latencia ni reconstrucción de históricos antiguos. Siguiente paso documental: sincronizar el commit de cierre en ENVY, GitHub y TradingCorePro; compartir ZIP y documentación actualizados. Próxima funcionalidad según ROADMAP: FUND-02 en conversación nueva, salvo cambio de prioridad acordado.


## MOM-01 - Despliegue en TradingCorePro (14/12/2026)

- MOM-01 finalizado y validado en produccion.
- Commit funcional: 864e86b.
- ENVY, GitHub y TradingCorePro sincronizados.
- ENVY: 654 passed, 17 warnings.
- TradingCorePro: 653 passed, 1 skipped, 17 warnings.
- Pruebas adicionales de retencion: 2 passed.
- Motivo de la prueba omitida no identificado.
- Validacion funcional de BacktestWeb y Momentum correcta.
- PostgreSQL operativo durante todo el despliegue.
- Scheduler permanece deshabilitado.
- Lanzadores locales y stashes preservados.
- Commit anterior del servidor: e6c0faf.
- Sin migraciones SQL ni nuevas dependencias.
- Limitaciones de exportacion historica aceptadas.
- WARM-01 aplazado como mejora independiente.
- Siguiente funcionalidad: HIST-01.
- Abrir una nueva conversacion para HIST-01.


## MOM-01 — Referencia histórica previa a la consolidación (14/12/2026)

Esta sección documenta el estado previo al despliegue y queda supersedida por la sección de cierre anterior. ENVY-JUANTXU, rama `feature/momentum` creada desde `0b8224b`, Python 3.13.7 (.venv). Dos stashes preexistentes preservados al inicio. Sin commits, push ni despliegue de MOM-01; comprobar nuevamente Git antes de consolidar. Último estado comunicado: 12 archivos funcionales modificados y 8 nuevos.

- MOM-01.2 a 01.5 y correcciones 01.6A/B/C aplicadas en ENVY. ROC porcentual del cierre y EMA del ROC (14/9 configurables), una instancia, desactivada por defecto. Ocho condiciones simétricas por lado, roles OFF/señal/filtro, cuatro filtros globales de compra. Sin migración SQL.
- Cálculo causal, sin modificar el calentamiento automático del motor; se conserva la lógica anterior, las excepciones Buy & Hold y posición inicial de diagnóstico y los stops nativos. No hay calentamiento previo adicional.
- Subpestaña, ayudas de controles y modal con ejemplos; configuración JSON y recuperación histórica. Panel MOM/EMA-MOM con nivel cero, integrado en gráfico nativo. Alineación visual confirmada; interacción dinámica y ayudas en navegador no confirmadas expresamente.
- Regresión final funcional comunicada: **654 passed, 17 warnings in 12.22s**, 54 pruebas gráficas. Una advertencia nueva de Bokeh/backtesting durante la prueba de drawdown, sin fallo. Scheduler no activado; no se ha probado su ejecución real.
- Validación real: tandas 62–66 diarias y 67–68 semanales. Tanda 64: 865 señales técnicas coherentes con las condiciones; 65/66: filtro global positivo sobre EMA, una entrada adicional al desactivar MOM y coincidencia de 1.435 valores numéricos comunes. Tanda 68: 32 señales técnicas coherentes, 68/71 registros con MOM. No se ha comprobado ejecución real mensual ni intradiaria ni contraste independiente exhaustivo contra OHLCV.
- CSV individual: 35 columnas; global: 332 columnas y 86.610 registros en muestra, 140 segundos (aceptado). Nueve campos MOM añadidos sin eliminar los anteriores. Cobertura completa en nuevas tandas diarias 62–66; tres stops semanales de la 68 sin referencia acreditada en columnas MOM, aunque conservan contexto de protección. Las reconstrucciones no equivalen a una instantánea original garantizada.
- Decisión del responsable: no ampliar reconstrucción de tandas antiguas ni optimizar exportación ahora. Mantener NO_DISPONIBLE en referencias ambiguas, especialmente stops no diarios. Sin reescritura SQL. La muestra global tenía 77.352 registros sin MOM, principalmente semanales antiguos; no constituye un defecto operativo de las nuevas señales.
- Pendiente de consolidación: revisar diff, documentación y estado Git; solicitar autorización de commit. Próxima funcionalidad independiente: HIST-01. Registrar WARM-01 como mejora transversal futura, sin prioridad cerrada. Mantener Scheduler y producción sin cambios hasta autorización.


## Continuidad vigente — planificación acordada (14/12/2026)

- FUND-01A.5 cerrado y consolidado en `eb67bed`, según confirmación del responsable. Referencia anterior de validación: `3ba7397`, 600 pruebas superadas y dos stashes preservados. No se ha reconfirmado el estado actual de Git, stashes, pruebas ni producción en esta conversación.
- Próxima funcionalidad: **MOM-01 — Diseño e integración del indicador Momentum**, en conversación independiente. Prioridad urgente. Acordar fórmula, señales, filtros, parámetros e integración tras revisar código vigente; no iniciar cambios de código antes del acuerdo de alcance.
- Siguiente bloque: **HIST-01 — Rediseño del historial SQL y operaciones detalladas**. Revisar utilidad de columnas, métricas adicionales, formato y presentación de ACT_SL. No eliminar eventos ni reescribir históricos por este acuerdo.
- Orden posterior: FUND-02, DATOS-01, FUND-03, FUND-07.1 (atomicidad/concurrencia), FUND-04/05/06, FUND-07 restante, FUND-08, MOTOR-02/03, SQL-01/02, SCHED-01/02/03, RET-01/02. MANT transversal y CARTERA futura. Prioridades flexibles; detalle canónico en ROADMAP. Preservar pendientes residuales anteriores y adelantar recuperación SQL ante riesgos de datos.
- Entorno a decidir por incremento según riesgo: ENVY preferente para pruebas de motor, indicadores, cálculos, concurrencia y cambios PostgreSQL; servidor posible para cambios de bajo riesgo, aislados de la instancia activa. No implica autorización de despliegue. Mantener Scheduler desactivado hasta revisión y autorización; preservar stashes, datos y configuraciones.
- Agrupar comprobaciones independientes de PowerShell y solicitar confirmación solo cuando sea imprescindible. Antes de editar, reconfirmar rama, HEAD, árbol de trabajo, stashes, entorno y regresión pertinente. Usar código actualizado del repositorio como fuente de verdad.
- Este acuerdo es de planificación, no de implementación. No modifica contratos de arquitectura, fórmulas, estrategias ni datos. Sin impacto funcional esperado sobre los resultados de las estrategias. Revisar manual, ayudas e impacto en cada entrega. No se han realizado commits, push ni despliegues en esta conversación.


## FUND-01A.5 - Validacion integral cerrada (14/12/2026)

Estado vigente: FUND-01A.5 cerrado tecnicamente.
Esta seccion prevalece sobre los checkpoints historicos anteriores.

### Entorno y alcance

- ENVY, rama feature/deduplicacion-tandas, referencia 3ba7397.
- Regresion: 600 passed, 14 warnings in 22.44s.
- Dos stashes preexistentes preservados.
- Algoritmo fundamental sin cambios respecto a 43f7f13.
- Sin cambios funcionales, nuevos backtests, actualizaciones de
  fundamentales, intervenciones en Scheduler ni despliegues.

### Evidencia historica

- Tandas 61 y 96: 4864 registros contrastados sin discrepancias.
- CSV global anterior: 83647 registros, 374 activos, 297 columnas,
  13541 reconstrucciones independientes, cero discrepancias.
- CSV historico no localizado posteriormente en Descargas.
  Evidencia anterior conservada y complementada con el CSV actual.

### Validacion integral actual

- Archivo: HISTORIAL_GLOBAL_SISTEMA.csv.
- Tamano: 154446592 bytes.
- SHA256:
  6d95cec29afa051443951a02c0926a28ed7bd4a8f2fdbf945e68243c89d3cf59
- 83480 registros, 374 activos y 300 columnas.
- 11 columnas originales, 274 dinamicas y 15 fundamentales.
- Cero cabeceras duplicadas o vacias.
- 42431 compras, 40926 ventas y 123 eventos ACT_SL.
- 48082 reconstrucciones completas, 19812 parciales,
  15586 sin datos y cero errores de fuente.
- 206881 comprobaciones matematicas, cero incidencias.
- 13627 reconstrucciones independientes por activo y fecha.
- Ocho metricas y seis campos de trazabilidad y estado contrastados
  sin importar TradeEnricher, con cero discrepancias.
- 67894 fechas de publicacion y 62635 fechas de precio verificadas.
- Cero incumplimientos del corte temporal operativo.

### Conciliacion SQL

- PostgreSQL local trading_db, puerto 5433, directorio data_pg de ENVY.
- Transaccion READ ONLY, aislamiento REPEATABLE READ.
- 14 usuarios, 646 simbolos, 5661 resultados y 83480 trades.
- Cero trades huerfanos y cero trades sin propietario.
- Coincidencia exacta de multiplicidad y contenido de las columnas
  originales y dinamicas mediante huellas SHA256.
- 274 claves dinamicas coincidentes y correctamente ordenadas.
- Cero filas omitidas, adicionales o diferentes.

### Compatibilidad con MOTOR-01

- 149 registros acreditados con version motor01_native_v1.
- 42 close_close y 107 close_open.
- 83331 registros historicos sin modelo acreditado.
- Cero discrepancias fundamentales o de metadatos.
- 123 eventos ACT_SL, de los que 77 disponen de fundamentales.
- 12 ventas por stop nativo verificadas.
- 21 registros con fecha de senal anterior a la de ejecucion;
  128 del mismo dia.
- 16 referencias de precio iguales o posteriores al dia de senal,
  pero estrictamente anteriores al dia de ejecucion.
- El corte fundamental se refiere a la fecha efectiva del registro,
  no necesariamente a la fecha de decision.
- Los ACT_SL reciben fundamentales, pero no constituyen nuevas
  operaciones economicas.
- _execution_state excluido del CSV global y disponible mediante
  exportacion JSON complementaria.
- La diferencia neta de -167 registros respecto al CSV anterior
  es compatible con 316 registros historicos menos y 149 nuevos.
  No se acredita la identidad individual de los registros eliminados.

### Aceptacion y limitaciones

- A/B/C/D: superados mediante evidencia directa.
- E/F: aceptados mediante pruebas automatizadas y evidencia anterior,
  sin nueva auditoria exhaustiva de seguridad del servidor.
- G: aceptado para el uso manual previsto.
- H: aceptado con reservas operativas previamente acordadas.
- Referencias anteriores de rendimiento: tanda 96 entre 8 y 20
  segundos y CSV global aproximadamente 60 segundos.
- Sin pruebas de estres ni medicion exhaustiva de memoria.
- Reconstruccion con fuentes locales disponibles actualmente, no
  instantaneas historicas originales certificadas.
- No interpretar los fundamentales de ejecucion como informacion
  necesariamente disponible en la fecha de senal.
- Fund_Observaciones no contrastado literalmente por el verificador.
- Pendiente independiente: escritura atomica y concurrencia de
  archivos fundamentales, coordinada con FUND-07.
- Pendiente independiente: grupos historicos de resultados
  potencialmente repetidos. No eliminar ni deduplicar sin auditoria.

### Continuidad

- FUND-01A.5 tecnicamente cerrado, sin cambios de codigo.
- Registrar el cierre documental mediante commit especifico,
  previa revision y autorizacion.
- Revisar las prioridades originales de ROADMAP y seleccionar
  la siguiente funcionalidad en una conversacion independiente.
- Mantener separados desarrollo, produccion y Scheduler.
- No activar servicios ni desplegar sin autorizacion expresa.

## INC-GRAF-01 - cierre funcional en desarrollo (08/12/2026)

Esta referencia prevalece sobre los próximos pasos históricos inferiores.
ENVY: rama `feature/deduplicacion-tandas`, base `50589b4`; commit funcional `264f1b5`, 12 archivos consolidados. Sin push ni despliegue.
Dos stashes preexistentes no intervenidos. Regresión final comunicada por ENVY:
**600 passed, 14 warnings in 15.08s** (12 avisos de posiciones abiertas,
dos de compra rechazada); 14 pruebas más que la referencia de 586.

- Regeneración desde configuración histórica, clase de estrategia aislada,
  contraste de métricas, diario y estado final; no escritura SQL al consultar.
  Compatibilidad específica con el metadato native_stop_enabled ausente en
  estados MOTOR-01 antiguos. No afirmar identidad de los datos originales.
- Gráfico nativo Bokeh ampliado: Equity superior incluso sin trades cerrados,
  EMA superpuestas, Compra/Venta simuladas, stop escalonado causal con motivo,
  vigencia y separación por operación. Señales pendientes permanecen internas.
  Título: símbolo | intervalo | estrategia | tanda.
- Nuevas tandas sin HTML ni snapshots gráficos persistidos. Los gráficos
  antiguos sin modelo acreditado se conservan con advertencia, sin migración.
- Validación visual ZTS tandas 7/8/9 (IDs 84980/84981/84983), ambos modelos;
  tanda 9: patrimonio 11601.44642, compra 61 a 163.39, stop 172.359,
  sin venta. Coincidencia de cabeceras confirmada por el usuario.
- PostgreSQL trading_db: antes y después de consultar gráficos, huellas
  SHA-256 idénticas para 5671 resultados y 83745 registros de trades.
- Nueva tanda XLF 10 (84984), semanal EMA+STOCH BE/SWING: retorno 56.72%,
  DD -13.68%, equity 15671.525044, 3 compras, 2 ventas, 46 ACT_SL,
  una posición abierta; grafico_html NULL. Indicadores y stop visibles.
- Tras ejecutar XLF faltan 11 resultados y 316 registros previos; la interfaz
  confirma retención automática autorizada de cinco tandas. Compatible con
  retención existente; no se identificaron individualmente las filas borradas.
  No atribuir la reducción a la consulta gráfica ni afirmar auditoría de borrado.

Límites: no compatibilidad gráfica completa anterior a MOTOR-01; casos
SLR.MC/SAB.MC no revalidados específicamente; rendimiento intradiario extenso
 y reconstrucción fundamental real pendientes de validación específica.
Scheduler real y correo no probados aquí; producción no intervenida.

Siguiente paso historico: retomar FUND-01A.5 D.3.3 y los bloques
restantes. Completado el 14/12/2026; consultar el cierre vigente al
inicio de este documento. DATOS-01 y CARTERA preservados.
No activar Scheduler ni desplegar sin autorizacion.

## MOTOR-01 - cierre funcional y continuidad (08/12/2026)

Esta sección es la referencia vigente y prevalece sobre estados, propuestas
y próximos pasos históricos inferiores. El motor está consolidado en desarrollo;
no equivale a autorización de despliegue ni a validación universal de estrategias.

### Estado Git y evidencia

- ENVY, rama `feature/deduplicacion-tandas`, HEAD `b3b6b34`, árbol limpio
  confirmado por el usuario. Sin push ni despliegue durante MOTOR-01.
- `9858659`: contrato y arquitectura futura de carteras documentados.
- `28bb168`: historial consolidado y protección/ejecución nativa (.1 y .2).
  Regresión intermedia: 523 y 562 pruebas superadas respectivamente.
- `5d0d0a6`: integración web/SQL/exportaciones y metadatos (.3), 582 pruebas.
- `b3b6b34`: configuración efectiva y pruebas Scheduler (.4), **586 passed,
  13 warnings in 13.00s**. Las advertencias corresponden a 11 escenarios
  de posiciones abiertas y dos de compra rechazada. Incremento neto: 80 tests
  respecto de las 506 pruebas originales. No se repitió la suite tras el commit.
- Mantener stashes preexistentes; no se ha reconfirmado su lista al cierre.
  Producción conserva su último estado comunicado, no reconfirmado aquí.

### Contrato implementado y validado

- Historial económico derivado de ejecuciones nativas; contexto técnico
  asociado por tag, eventos ACT_SL y señales pendientes diferenciados.
  Compra rechazada sin registro económico ni stop residual. PnL y comisión
  de venta confirmados por el motor. Los seis escenarios A-F repetidos tras
  .1 acreditaron, entre otros, PnL -1620,432 y comisión 36,432 en B, y cero
  compras en F. Los cierres artificiales se excluyeron del historial operativo.
- Modelo `motor01_native_v1`: `close_open` principal y `close_close`
  comparativo; ambos con stop nativo y sin liquidación artificial final.
  El modelo comparativo no reproduce necesariamente el antiguo motor.
  Stop intravela con igualdad, recuperación y gaps; cálculo a vela cerrada,
  sin aplicación retroactiva. Si el nivel calculado queda por encima del
  cierre, se solicita salida a mercado; stop base 0 % y 100 % rechazados.
  Conservar la atribución aunque el SL nativo se pierda tras un gap.
- Posiciones abiertas valoradas a mercado; métricas de trades cerrados
  separadas de patrimonio. Capital independiente por símbolo, no cartera
  multiactivo compartida. No equiparar simulación con ejecución real.
- Modelo seleccionado en web y configuración del Scheduler; metadatos de
  ejecución y estado final en JSON existente de SQL sin migración; cantidades,
  comisiones de cierre y fechas en contexto. CSV individual conserva columnas;
  CSV global incorpora parámetros dinámicamente; JSON de estado complementario.
  Históricos anteriores no se reetiquetan ni se reescriben.
- Ajuste .4: persistir `native_stop_enabled` efectivo, mostrar N/D en Win Rate
  sin operaciones cerradas, ordenar parámetros de ejecución en configuración.
  Pruebas Scheduler con dependencias externas sustituidas, sin correo real.

### Validación funcional en ENVY

- ZTS 1d, 2023-01-01..2026-03-16, EMA lenta 200, sin comisión: auditoría
  trailing base 5/10/15 % con 12/5/4 ventas por stop, código 0; auditoría
  combinaciones base, break-even, swing y RSI también código 0. No prueba
  rentabilidad futura ni cobertura de todos los activos/configuraciones.
- BacktestWeb con EMA ascendente, stop 10 %, comisión 0,002 por lado,
  capital 10000: tandas de prueba 7 (Close/Close) y 8 (Close/Open).
  Cinco compras y cinco ventas por modelo; 32 ACT_SL por tanda. Retornos
  mostrados -21,07 % y -21,05 %, respectivamente; exportaciones individuales
  auditadas con PnL -2107,1973 y -2105,0266. Entradas Close/Open posteriores
  a las señales y stops intravela identificados. No se compararon todas las
  aperturas con una fuente OHLC independiente en esta fase.
- Tanda 9 corregida (fecha final 2024-02-29, no fecha inicial): una compra,
  13 ACT_SL, cero ventas. CSV y JSON `Estado_Tanda_9.json` recuperados.
  ZTS, TC-1, 61 acciones a 163,39 el 09/11/2023, stop 172,359, último cierre
  189,97, equity 11601,44642, PnL bruto no realizado 1621,38, sin señales
  pendientes. Comisión de entrada inferida 19,93358, ya descontada del
  patrimonio; no incluye futura comisión de salida. JSON confirma alcance
  simulated/per_symbol y versión/modelo. No exige liquidación artificial.
- Incidencia operativa de web sin usuarios/estrategias: puerto 5433 no
  escuchaba; 5432 correspondía a AutoPromjet. Reinicio mediante start_web.bat
  recuperó funcionamiento. No se restauraron ni migraron datos; causa exacta
  del arranque inicial no acreditada. Usar lanzador habitual y no tocar 5432.

### Pendientes explícitos y siguiente conversación

- MOTOR-01: implementación consolidada y validación funcional representativa
  completada; quedan prueba visual de los ajustes .4 (nueva tanda, no cambiar
  anteriores), ejecución programada real del Scheduler y entrega de correo
  pendientes. No habilitar Scheduler ni desplegar sin autorización. Revisar
  presentación de comisión de entrada abierta y etiqueta de último cambio.
  Manual/ayudas e impacto funcional deben revisarse antes de promoción.
- **Siguiente línea: INC-GRAF-01**, en una conversación nueva. Revalidar
  diagnóstico histórico contra b3b6b34 o HEAD actual. Regenerar bajo demanda
  desde configuración efectiva guardada; no mezclar parámetros actuales,
  no escribir SQL, no guardar HTML completo ni crear tandas/correos al mirar.
  No se exige compatibilidad gráfica retroactiva; no borrar históricos.
  Si difieren datos/motor/resultados, advertir que es recálculo y no confundir
  cabecera histórica con gráfico nuevo. Preservar gráfico nativo completo.
- Incluir capa opcional de stop escalonado, vinculada a cada operación:
  entrada confirmada, ACT_SL, motivo y fecha de cálculo/entrada en vigor,
  salida efectiva por stop (incluidos gaps) o técnica; cortar al cierre y
  mantener hasta última vela si abierta. No interpolar ni anticipar niveles.
  Mostrar compras abiertas, patrimonio aun sin trades cerrados, señales
  pendientes diferenciadas y herramientas/leyenda nativas. Verificar con
  tandas 7/8/9 y casos originales INC-GRAF-01; no fabricar cierre artificial.
- Después: retorno obligatorio a FUND-01A.5 D.3.3, verificador del CSV global
  de 83.647 filas; continuar D.4-D.7, E, F, G, H. Conservar evidencia previa.
  Revisar significado de fecha de señal, ejecución, stop vigente/activación,
  fecha de referencia fundamental; no atribuir causalidad fundamental a las
  exportaciones técnicas auditadas. DATOS-01 sigue pendiente de priorización.
- Coordinar MOTOR-02/03 evitando repetir alcance ya cubierto y revisar riesgos
  residuales. CARTERA-01..10 sigue planificación futura, sin capital compartido
  ni cartera real implementados. Mantener el principio de extensibilidad.
- Agrupar comprobaciones independientes y actualizar documentación al cierre
  de cada línea según acuerdo del usuario. En la nueva conversación consultar
  documentos vigentes y confirmar Git/entorno, sin asumir sincronización de ZIP.

## MOTOR-01 - contrato aprobado y evolución hacia carteras (07/12/2026)

Este apartado prevalece sobre las decisiones y próximos pasos históricos
inferiores cuando exista discrepancia. No implica implementación ni cierre.

### Estado y evidencia adicional

- ENVY: rama `feature/deduplicacion-tandas`, HEAD `1b79b42`, árbol limpio
  confirmado tras el commit documental (143 líneas añadidas). El diff
  43f7f13..HEAD limitado a trading_engine, scenarios y tests no mostró
  diferencias. ZIP documental 1b79b42 verificado; código de referencia
  43f7f13. Regresión de referencia: 506 passed en 16,13 s, no repetida.
- Inspección local de backtesting.py 0.6.5: `buy(sl=..., tag=...)`,
  `Trade.sl`, `Trade.tag`, `Strategy.trades`, `closed_trades` y `orders`.
  El bróker procesa órdenes antes de strategy.next(); el tag se hereda
  de la entrada, no identifica por sí mismo el motivo de salida.
- Diez escenarios adicionales con Probe (22 escenarios comunicados en
  total, incluidos los doce anteriores). No son pruebas de integración
  del motor modificado ni sustituyen la regresión general.

| Escenario Probe | Resultado observado |
|---|---|
| Stop intravela e igualdad | Venta 04/01 a 95; PnL -533,61; comisión 38,61 |
| Gap bajo stop 95 | Venta 04/01 a 88; PnL -1225,224; comisión 37,224; SL nativo None |
| Stop dinámico 98, ambos modelos | Venta 04/01 a 98; PnL -237,204; comisión 39,204 |
| Compra rechazada | Capital 50; ninguna operación ni orden pendiente |
| Posición abierta | Sin cierre final: una abierta, stop 95, equity 10178,2 |
| Cierre artificial | Una cerrada a 101 el 05/01 pese a último cierre 102; equity 10059,202 |
| Stop primera vela protegida, Close/Close | Entrada 02/01, salida 03/01 a 95 |
| Stop vela de entrada, Close/Open | Entrada y salida 03/01, salida a 95 |

Capital 10.000 salvo rechazo; comisión 0,002 por lado; 99 unidades en
las operaciones ejecutadas y tag COMPRA-001 conservado. Las pruebas
confirman capacidades nativas, no todos los casos límite. El campo SL
puede perder el nivel tras un gap: conservar stop vigente y motivo con
contexto independiente de los importes económicos.

### Contrato funcional aprobado

- Close/Open como modelo operativo principal: señal a vela cerrada,
  orden técnica con ejecución de referencia en la apertura siguiente.
  Close/Close como referencia comparativa identificada, no como precio
  real garantizado. No confundir precio de señal y precio ejecutado.
- Stop a mercado nativo intravela, incluido contacto exacto y gaps.
  Preservar reglas de cálculo de stop base, swing, break-even y RSI;
  aplicar nuevos niveles solo tras estar disponibles. El stop inicial
  debe proteger desde la entrada simulada conforme al contrato temporal.
  Priorizar detección y motivo frente a precisión del precio real.
- Desactivar liquidación artificial en el modelo operativo. Valorar
  posiciones abiertas a mercado; separar PnL realizado/no realizado,
  patrimonio, exposición y órdenes pendientes. Revisar métricas nativas
  de operaciones cerradas y costes de liquidación estimados.
- Una fuente económica para la simulación: operaciones nativas, abiertas
  y cerradas, no solo _trades. Conservar señal, contexto, identificador
  y eventos ACT_SL sin duplicar contabilidad. No registrar solicitudes
  rechazadas como compras. Identificar salida por stop incluso con SL
  nativo ausente. Mantener compatibilidad de consumidores cuando sea viable.
- Identificar versión/modelo y configuración de cada resultado. No
  reescribir históricos ni presentar modelos distintos como equivalentes.
  Diseño de persistencia y migración aún pendiente de aprobación.

### Secuencia de implementación prevista

1. MOTOR-01.1: historial consolidado y asociación señal/orden/ejecución.
2. MOTOR-01.2: stop nativo y causalidad; prueba de gaps, igualdad,
   actualización no retroactiva, entrada/salida en misma vela y reentrada.
3. MOTOR-01.3: Close/Open principal, referencia Close/Close y posiciones
   abiertas sin cierre artificial; comprobar última vela y órdenes pendientes.
4. MOTOR-01.4: coherencia económica y valoración a mercado.
5. MOTOR-01.5: SQL, gráficos y exportaciones; verificar unidades y contrato.
6. MOTOR-01.6: identificación/versionado del modelo (diseñar desde .1).
7. MOTOR-01.7: comparación con estrategias reales y regresión completa.

Incrementos coordinados con MOTOR-02/03, sin duplicar responsabilidades.
Primer paso: diseño localizado en Logica_Trading, System y runner, tests
reproducibles A-F y casos límite. Agrupar comprobaciones independientes
sin decisiones intermedias; una acción manual por turno. No modificar
código ni efectuar commits/push sin autorización correspondiente.

### Visión futura aprobada: CARTERA

- Universos de activos configurables por fundamentales, margen de seguridad,
  Full Ratio y fortaleza técnica; ranking y radar de oportunidades.
- Backtesting de cartera multiactivo con capital compartido, prioridad
  entre señales simultáneas, liquidez, exposición y dimensionamiento por
  riesgo. No equivale a sumar backtests individuales. Universos históricos
  causales: fechas de publicación, composición y sesgo de supervivencia.
- Cartera real y diario: compras/ventas manualmente confirmadas, cantidades,
  precios, fechas, comisiones, motivo y notas, stops reales, ventas parciales,
  aportaciones/retiradas y dividendos. Calcular PnL realizado/no realizado;
  conciliar con datos del bróker, sin asumir ejecución por señal simulada.
- Comparar cartera real, simulada y benchmark ajustando flujos y periodos.
  Scheduler de oportunidades y protección: correo a vela cerrada, señales,
  cambios de stop, posibles ejecuciones pendientes de confirmación.
- Principio transversal: diseñar lo presente para facilitar lo futuro,
  sin construir infraestructura prematura. Reutilizar lógica técnica y
  fundamental, separar ejecución, contabilidad, persistencia e interfaz;
  no ligar el contrato de dominio a internals de backtesting.py. No asumir
  que esa biblioteca resuelve capital compartido multiactivo.

CARTERA queda fuera del alcance de MOTOR-01; IDs y criterios en roadmap.
Conservar orden acordado MOTOR-01 -> INC-GRAF-01 -> FUND-01A.5 D.3.3
(CSV global 83.647 filas; después D.4-D.7, E, F, G, H) -> plan original.
DATOS-01 sigue pendiente de priorización; calidad OHLCV y validación
fundamental son dependencias de la simulación multiactivo. Stashes y
producción preservados según último estado conocido. No activar Scheduler.
Revisar manual, ayudas e impacto funcional al implementar/cerrar bloques.

## MOTOR-01 - diagnóstico experimental en ENVY (07/12/2026)

Esta actualización complementa la continuidad prioritaria inferior; no cierra
MOTOR-01, INC-GRAF-01 ni FUND-01A.5.

### Base verificada

- ENVY: rama `feature/deduplicacion-tandas`, HEAD `7866c14`, árbol limpio;
  dos stashes en main preservados (WIP tras handoff y WIP rutas scheduler).
  Diff 43f7f13..7866c14: solo handoff y roadmap, 349 líneas añadidas.
  El ZIP de código 43f7f13 es la referencia funcional equivalente.
- Python 3.13.7; backtesting.py 0.6.5, misma versión que la comunicada
  en producción. Runner con `trade_on_close=True`, `finalize_trades=True`.
  Regresión de referencia: 506 passed en 16,13 s; no repetida en esta sesión.
- Pruebas sintéticas offline comunicadas por el responsable en ENVY:
  seis escenarios aislados de backtesting.py y seis con System/runner real.
  OHLC válidos, sin proveedores ni persistencia SQL de los escenarios.
  No se ha modificado código ni producción, ni realizado commits/push.

### Contrato operativo acordado con el responsable

- TradingCore analiza velas cerradas y genera información para operativa
  manual. El usuario compra/vende y fija o modifica el stop en su bróker.
  Scheduler y correo son el mecanismo previsto de seguimiento al finalizar
  cada periodo; verificar disponibilidad de la vela cerrada y latencia real
  cuando se retome SCHED. No asumir ejecución automática ni identidad entre
  cartera simulada y cartera real.
- Prioridad: detectar que se ha alcanzado/traspasado un stop a mercado
  previamente establecido, incluso si el cierre recupera el nivel. Para
  largos, Low <= stop vigente implica activación en el modelo idealizado.
  Si Open <= stop, usar como referencia Open; en otro caso, Stop, sin
  garantizar precio real ni ausencia de deslizamiento. La detección y el
  motivo de venta priman sobre la precisión del precio estimado; mantener
  coherencia económica y registrar la vela de ejecución y el stop vigente.
- Calcular/actualizar stop con vela cerrada; el nuevo nivel solo puede
  actuar después de estar disponible y establecido, no retroactivamente
  sobre Low de la misma vela. Distinguir stop vigente y nuevo candidato.
  Aplicar esta regla a stop base, break-even, swing y trailing por RSI.
  Una posición liquidada no debe seguir gestionándose como abierta.
  Política de reentrada en la misma vela, stop inicial y prioridad entre
  órdenes pendientes requieren diseño y pruebas.
- Las señales técnicas también se conocen al cierre. Close/Close es el
  modelo vigente, no garantía de ejecución real a ese precio. Close/Open
  y uso de órdenes stop nativas son alternativas de diseño; no se ha
  aprobado cambiar el modelo de ejecución técnica ni finalize_trades.
  Los cierres artificiales de fin de muestra no son instrucciones de venta.

### Evidencia y hallazgos

H01: inspección local de Position.close/Trade.close confirma que solicitan
una orden pendiente, no liquidación inmediata. H02: Trade.pl y pl_pct
antes de liquidar no incluyen las comisiones definitivas. H03: prueba
independiente con seis velas OHLC válidas (Low de tercera vela corregido a
97), 10 unidades a 100, comisión 0/0,002 por lado:

| Modelo | Salida | PnL sin comisión | PnL con comisión | Retorno neto con comisión |
|---|---:|---:|---:|---:|
| Close/Close | 84 | -160 | -163,68 | -16,368 % |
| Close/Open | 82 | -180 | -183,64 | -18,364 % |
| Close/Close, stop nativo 95 | 88 | -120 | -123,76 | -12,376 % |

Entrada 02/01/2026 para Close/Close y 03/01 para Close/Open; salida 04/01
para Close/Close y stop nativo, 05/01 para Close/Open. En las ventas
manuales, tras position.close(), Exit=None, PnL=-160 y comisión=0.

Prueba System/runner real: posición inicial de diagnóstico, EMA v3 sin
señales, stop base 5 %, 6 velas diarias desde 01/01/2026, 99 unidades
cuando capital 10.000; capital 50 en F. Comisión 0,002 salvo A.

| Caso | Registro manual | Operación nativa | Equity final |
|---|---|---|---:|
| A gap, sin comisión | Compra 02/01 a 100; venta 04/01 a 84, PnL -1584, -16 % | Coincide; comisión 0 | 8416 |
| B gap, con comisión | Igual a A, comisión 0 | PnL -1620,432; -16,368 %; comisión 36,432 | 8379,568 |
| C Low 90, Close 100 (04/01) | Solo compra; stop 95 no activado | Cierre final 05/01 a 100; PnL -39,6 | 9960,4 |
| D Low y Close 95 (04/01) | Solo compra; stop 95 no activado | Cierre final 05/01 a 96; PnL -434,808 | 9565,192 |
| E precios ascendentes hasta 104 | Solo compra; stop final 98,8 | Cierre final 05/01 a 103; PnL 256,806 | 10256,806 |
| F capital insuficiente | Compra registrada a 100, stop 95 | Orden cancelada; cero trades | 50 |

H04: discrepancia de PnL/retorno/comisión reproducida en el registro manual
(B). No se ha ejecutado DBStore ni comprobado SQL real para estos casos.
H05: cierres finales nativos sin venta manual (C/D/E); E usa penúltimo
cierre, investigar semántica de la biblioteca y distinguir liquidación
estadística de señal operativa. H06: compra ficticia por orden cancelada
(F), con estado de stop residual. H07/H10: incumplimiento del contrato
stop intravela e igualdad (C/D). H08/H09/H11-H14: causalidad, realismo
operativo, vigencia de stop, gaps, cartera real y scheduler pendientes de
validación adicional; gaps ya caracterizados en la prueba aislada.

Runner extrae estadísticas nativas de bt.run() y registros manuales de
strategy.trades_list; DBStore consume los valores del registro manual.
Revisar el mapeo efectivo y unidades de retorno hasta SQL/CSV, sin inferir
que todos los registros históricos son erróneos. No se ha cuantificado
el impacto histórico ni auditado aún todas las vías de compra/venta.

### Próximo incremento

1. Diseñar la separación señal/orden/ejecución confirmada y el contrato de
   stop vigente frente al nuevo stop. Evaluar el uso de stops nativos y
   cómo registrar sus ejecuciones (incluidos motivos y contexto).
2. Convertir A-F en pruebas offline reproducibles; añadir gaps de entrada,
   venta técnica con costes, última vela, actualización de stop sin
   retroactividad, protección inicial, prioridad y reentrada. Aislar el
   cierre final estadístico de la posición operativa.
3. Aprobar alcance antes de editar; priorizar detección de stop y
   conciliación de operaciones ejecutadas. Coordinar MOTOR-02/03 sin
   duplicar IDs. No cambiar Close/Close ni esquema SQL por defecto.
4. Validar persistencia con datos aislados, regresión general, efecto
   sobre estrategias y documentación de usuario/impacto antes del cierre.
   No reescribir históricos ni desplegar sin autorización.

INC-GRAF-01 sigue en pausa; DATOS-01 pendiente de priorización.
Tras MOTOR-01, retomar INC-GRAF-01 y después FUND-01A.5 exactamente en
D.3.3: verificador independiente de HISTORIAL_GLOBAL_SISTEMA (3).csv,
83.647 filas; después D.4-D.7, E, F, G, H. Conservar evidencia y revisar
su vigencia si cambia el motor.

## Continuidad prioritaria - interrupción técnica INC-GRAF-01 / MOTOR-01 (07/12/2026)

Este apartado complementa, no sustituye, el checkpoint FUND-01A.5 del
04/12/2026 que figura inmediatamente debajo. El desarrollo principal queda
pausado, no cerrado. La planificación canónica sigue en `Plans/ROADMAP.md`.

### Estado verificado y alcance

- ENVY: rama `feature/deduplicacion-tandas`, HEAD `ff6258c`, árbol limpio
  antes de esta actualización documental. Stashes preservados:
  `stash@{0}` WIP cambios locales inesperados tras handoff y
  `stash@{1}` WIP cambios inesperados rutas scheduler (ambos On main).
  Entorno virtual activo; `python -m pytest -q`: 506 passed in 16.13s,
  según salida del responsable el 07/12/2026.
- TradingCorePro: repositorio `C:\TradingCore\app`, rama `main`,
  HEAD `ff6258c`, etiqueta `deploy/envy-ff6258c`, 23 commits por delante
  de origin/main en la comprobación. Sin cambios rastreados; dos scripts
  sin seguimiento `start_scheduler_unattended.ps1` y
  `start_web_unattended.ps1`, preservar. Stash `stash@{0}`:
  TradingCorePro: respaldo local previo al despliegue ff6258c.
  Despliegue del 04/12/2026 comunicado por el responsable. Scheduler
  deshabilitado según último estado comunicado, no reconfirmado aquí.
- ZIP de código `TradingCore_revision_ff6258c.zip` y ZIP documental
  `TradingCore_docs_ff6258c.zip`: integridad comprobada, comentario Git
  `ff6258c87a52616d46c28ef512f6d8670110b8b9`. Son instantáneas,
  no sincronización automática. No compartir datos ni secretos.
- Diagnóstico estático, consultas de lectura y prueba sintética aislada
  del motor en producción; sin cambios funcionales, escrituras SQL
  intencionadas, regeneración de gráficos afectados, activación del
  scheduler, commits, push ni nuevos despliegues en esta investigación.
  Documentar y desarrollar en ENVY; traslado posterior solo autorizado.

### FUND-01A.5 - punto de retorno obligatorio

- Retomar D.3.3: extender el verificador independiente al
  `HISTORIAL_GLOBAL_SISTEMA (3).csv` (83.647 filas), conservar algoritmo
  y bloque Python de la conversación original; revisar rutas, casos
  extremos y posibles cambios de fuentes antes de ejecutar.
- A, B y C completados para las muestras examinadas; D en curso,
  D.3.3 ya validó 4.864 filas de tandas 61 y 96, sin discrepancias
  en 14 campos por fila. D.4-D.6 parciales, completar D.4-D.7 y E;
  F (permisos), G (consumidores externos) y H (rendimiento/concurrencia)
  pendientes de cierre. Ver detalle, limitaciones y resultados originales
  en el checkpoint inmediatamente inferior.
- No perder CSV de referencia ni verificador; su disponibilidad local
  deberá reconfirmarse al retomar. No repetir validaciones sin motivo,
  pero evaluar el impacto de correcciones del motor sobre su vigencia.
  Mantener pendientes de FUND, SQL, SCHED, RET y MANT del roadmap.

### INC-GRAF-01 - regeneración gráfica (diagnóstico avanzado, en pausa)

- Casos comunicados en TradingCorePro: SLR.MC, 26/11/2026 11:06,
  EMA|BE 1h, EMA lenta 175, seis compras y seis ventas, retorno
  -28,70 %, DD 31,72 %, sin paneles Equity, Profit/Loss y Trades;
  SLR.MC, 20/11/2026 20:14, EMA|BE 1h, EMA lenta 75, mismo síntoma.
  SAB.MC, 25/09/2026 13:35, RSI+STOCH|BE/SWING/TSL-RSI 1d:
  retorno SQL +92,20 %, Equity gráfica final comunicada 97 %
  (escala no verificada), DD SQL 32,88 % frente a gráfico 5,3 %.
  No reproducidos todavía en ENVY; no se ha probado una causa común.
- `routes/main_bp.py`: `ver_grafico_completo(reg_id)` recupera resultado
  individual y comprueba acceso; prioriza `_regenerate_graph_html_on_demand`,
  luego snapshot/HTML legacy. El encabezado usa datos históricos incluso
  cuando el contenido es recalculado. La regeneración ejecuta el motor,
  sobrescribe `grafico_html` con JSON y hace commit sin comparar métricas
  ni trades históricos. `routes/config_helpers.py` mezcla base actual
  del propietario y parámetros guardados (`{**base_config, **params}`):
  claves históricas prevalecen, las ausentes pueden heredarse del presente.
- `Backtest.py` entrega `config_final` tanto al motor como a DBStore;
  `DBStore.py` guarda únicamente int/float/str/bool en `params_tecnicos`.
  Pérdida efectiva de parámetros funcionales aún no demostrada.
  Fechas SQL se derivan de configuración, no prueban cobertura real.
- `routes/graph_data.py` recupera un activo vía `descargar_datos_YF`,
  llama a `run_multi_symbol_backtest` y descarta estadísticas/trades
  devueltos; no comprueba explícitamente cobertura completa. La
  regeneración no reproduce las fases fundamentales del orquestador
  ordinario; impacto concreto pendiente. Revisar aislamiento de System,
  procedencia de precios y configuración efectiva.
- `routes/graph_render.py` reconstruye precio, Equity y Drawdown desde
  snapshot; no ofrece Profit/Loss como panel independiente. El constructor
  de snapshot en `Backtest.py` busca `_equity_curve` y `_trades` en
  `bt_results`, mientras el runner devuelve objeto Backtest: posible
  confusión con stats de `bt.run()`, pendiente de prueba. Nuevas ejecuciones
  también intentan persistir snapshots. No se ha medido tamaño SQL.
- Decisión del responsable: conservar reejecución bajo demanda de la
  estrategia guardada, sin guardar HTML completo en SQL; no exigir
  compatibilidad gráfica retroactiva ni recuperación de gráficos antiguos.
  La versión antigua con HTML en BD crecía y se ralentizaba, según
  experiencia comunicada. No autoriza eliminar datos existentes.
- Objetivo para nuevas ejecuciones: parámetros guardados fieles, gráfico
  nativo completo cuando corresponda, historial SQL intacto al visualizar,
  sin nuevas tandas ni correo. Distinguir resultados recalculados de los
  históricos si difieren; forma de aviso pendiente de acuerdo. Evaluar
  prescindir de nuevos snapshots solo tras revisar dependencias y aprobar
  alcance. No prometer igualdad histórica si datos/motor han cambiado.
  No hay corrección implementada.

### MOTOR-01 - próxima conversación: ejecución de órdenes y gaps

- MOTOR-01 ya existe en el roadmap: no crear un ID duplicado.
  Coordinar con MOTOR-02 (rentabilidad, costes, stops, posición inicial)
  y MOTOR-03 (causalidad/regresiones). No mezclar correcciones independientes.
- Producción: `backtesting.py 0.6.5`, firma del constructor comprobada
  mediante inspect. `Backtest_Runner.py` pasa cash y commission,
  `trade_on_close=True`, `finalize_trades=True`; otros valores por defecto
  de esta versión: spread=0, margin=1, hedging=False, exclusive_orders=False.
  No hay parámetro específico de gaps. Confirmar versión en ENVY.
- Prueba sintética aislada realizada en TradingCorePro, sin aplicación,
  SQL ni proveedores: seis velas diarias, compra a 100, comisión cero,
  una unidad; señal compra 02/01/2026, cierre manual 04/01/2026, stop
  nativo opcional a 95. OHLC: Open [100,100,100,88,82,85],
  High [101,101,102,90,86,87], Low [99,99,99,80,81,84],
  Close [100,100,98,84,85,86], Volume 1000 por vela.
  La tercera vela contiene Close inferior a Low; corregir esa inconsistencia
  al repetir la prueba en ENVY y comprobar que las conclusiones se mantienen.
  Resultados comunicados:
  - Close/Close, sin stop nativo: entrada 02/01 a 100, salida 04/01
    a 84, PnL -16, ReturnPct -0,16.
  - Close/Open, sin stop nativo: entrada 03/01 a 100, salida 05/01
    a 82, PnL -18, ReturnPct -0,18.
  - Close/Close, stop nativo: entrada 02/01 a 100, salida 04/01
    a 88, PnL -12, ReturnPct -0,12.
  El stop nativo activo no garantiza ejecución a 95 ante gap. Prueba
  de motor aislado, no prueba de las estrategias TradingCore.
- `Logica_Trading.py`: stop dinámico evalúa Close inferior a
  `my_stop_loss`, llama a `position.close()`; el registro manual utiliza
  precio efectivo si disponible o Close de señal como fallback. Investigar
  discrepancias de precios/fechas/PnL con `_trades`, comisiones, cierres
  finales (`finalize_trades=True`) y relación compras/ventas frente a
  operaciones completas. Proteger causalidad; no modificar Close/Close
  sin autorización. Selector Close/Open o protecciones intravela son
  propuestas no aprobadas; no confundir stop de cierre con orden nativa.
- Próximo paso: en nueva conversación MOTOR-01, reconfirmar Git y
  entorno si han cambiado, verificar versión de backtesting en ENVY,
  preparar tests sintéticos offline de TradingCore con OHLC válidos y
  comparar señales, órdenes ejecutadas, trades manuales, estadísticas
  y persistencia sin tocar datos reales. Verificar gaps, igualdad al
  stop, recuperaciones intravela, última vela, posición inicial y
  causalidad; separar alcance MOTOR-02/03 cuando proceda.

### DATOS-01 - calidad OHLCV (pendiente de priorización)

- Distinguir gap real de apertura, vela ausente dentro de sesión y
  vela inválida/incompleta. `Backtest_Runner.py` usa dropna sobre
  columnas seleccionadas; no rellena velas en ese paso.
  `Data_download.py` emplea 730d para intervalos intradiarios y max
  para otros; revisar restricciones por intervalo, caché y cobertura.
  Posible exclusión de la última jornada intradiaria por fecha final
  a medianoche y slicing inclusivo; verificar en pruebas sintéticas,
  incluyendo calendario, zona horaria, festivos y sesiones.
- No interpolar ni inventar precios; definir diagnóstico y política
  de datos antes de modificar descarga o motor. Preservar cachés reales.

### Secuencia de retorno

1. Consolidar esta documentación en ENVY, revisar diff y commit solo
   autorizado; no actualizar arquitectura sin cambio de contrato.
2. Abrir MOTOR-01; investigar primero integridad del motor, decidir
   correcciones y validar en ENVY antes de cualquier despliegue.
3. Volver a INC-GRAF-01 y resolver representación de nuevas estrategias
   con los requisitos acordados; DATOS-01 se priorizará según hallazgos.
4. Retomar FUND-01A.5 exactamente en D.3.3, completar validación y
   continuar roadmap original. No cerrar FUND-01A.5 por este paréntesis.
5. Cada modificación funcional requiere pruebas pertinentes, regresión,
   validación funcional, documentación de impacto y despliegue autorizado
   según procedimiento existente. La investigación documental por sí sola
   no exige desplegar ni reiniciar producción.

## FUND-01A.5 - Validacion integral en curso (04/12/2026)

Este punto de continuidad prevalece sobre los estados y siguientes pasos
historicos de las secciones inferiores. FUND-01A.4 quedo consolidado en
`43f7f13`; FUND-01A.5 sigue en validacion, no cerrado.

- ENVY-JUANTXU, rama `feature/deduplicacion-tandas`, HEAD `43f7f13`
  (feat: add CSV export contextual help and user documentation).
  Arbol limpio antes y despues de la regresion general.
  Dos stashes preservados: WIP cambios locales inesperados tras handoff
  y WIP cambios inesperados rutas scheduler.
- Bloque A completado: Python 3.13.7 en `.venv` de TradingCore;
  `python -m pytest -q`: 506 passed in 13.86s, segun salida del usuario.
- Entorno operativo verificado: HTTP 200 en 127.0.0.1:5001/login;
  PostgreSQL 5433 PID 77628 coincide con pg_ctl sobre data_pg local.
  PostgreSQL 5432 PID 22928; puerto 5000 libre en la comprobacion.
  BacktestWeb PID 30576, padre 62512 en .venv, modulo y puerto correctos,
  sin reloader. Arranque 03/12/2026 23:37:40; las tres plantillas de
  FUND-01A.4 tienen fechas de modificacion anteriores al arranque;
  commit 43f7f13 a las 23:50:33. Evidencia suficiente para continuar
  sin reinicio, no certificacion de modulos en memoria ni de la
  conexion efectiva del proceso web.
- Bloque B completado para las muestras examinadas: seis CSV anteriores
  y tres nuevas descargas. UTF-8 sin BOM, separador punto y coma,
  sin filas de ancho incorrecto ni cabeceras duplicadas comunicadas.
  Individual: 26 columnas (11 originales + 15 fundamentales);
  global: 297 en la muestra (271 dinamicas ordenadas, sin colisiones
  exactas ni nombres vacios). No garantiza ausencia de colisiones futuras.
- Tanda 61: 24 registros; comparacion anterior al enriquecimiento
  (11 columnas) y posterior (26) confirma los 264 valores originales
  identicos y en el mismo orden. Nueva descarga: unica diferencia
  respecto a la anterior enriquecida en Usuario, 24 registros,
  longitud UTF-8 de cuatro a cinco bytes; las otras 25 columnas
  identicas, incluidas las fundamentales. Compatible con usuario de
  sesion; identidad concreta y permisos pendientes de prueba.
- Tanda 96: 4.840 registros, 3.158.923 bytes; comparacion de referencias
  confirma 121.000 valores identicos y 4.840 diferencias solo en Usuario.
  Global: 83.647 registros, 154.361.924 bytes; las dos referencias
  anteriores tienen SHA-256 identico. En la revision comunicada de
  nuevas descargas se informo coincidencia de huellas con las referencias
  correspondientes; reconfirmar localmente si se requiere evidencia
  reproducible de esas huellas nuevas.
- Distribucion comprobada en referencias (completo/parcial/sin datos):
  tanda 61: 0/18/6; tanda 96: 3.085/1.287/468;
  global: 47.984/19.812/15.851. Cero ERROR_FUENTE observados.
- Bloque C completado (C.1 y C.2.1-C.2.6): conexion directa local
  mediante postgresql+pg8000, trading_db, puerto real 5433, PostgreSQL
  16.11, directorio data_pg verificado, transacciones READ ONLY y
  REPEATABLE READ. Inventario: 14 usuarios, 656 simbolos, 5.668
  resultados, 46 tandas por propietario y 83.647 trades.
  Comparacion por multiconjunto, preservando multiplicidad:
  global 83.647/83.647 filas, cero diferencias en las 11 columnas
  originales y las 271 dinamicas (23.588.454 celdas comparadas);
  claves dinamicas SQL/CSV identicas y orden exacto.
  Tandas 61 y 96: 24 y 4.840 registros respectivamente, coincidencia
  exacta de las diez columnas originales distintas de Usuario,
  con un unico propietario candidato y coincidente en cada tanda.
  Tanda 61: cinco resultados y cinco activos; tanda 96: 88 y 88.
  No se acredita aun el control de acceso ni la identidad de sesion.
- Integridad relacional: cero trades huerfanos, trades sin propietario,
  resultados sin usuario, sin tanda o sin activo. 2.377 resultados
  sin registros operativos; ninguno de ellos con total_trades positivo.
  42.580 compras y 41.067 ventas; la diferencia no permite inferir
  por si sola posiciones abiertas. No se auditan aqui las formulas
  del motor ni la equivalencia de todas las metricas agregadas.
- Hallazgo historico no bloqueante para FUND-01A: 539 grupos repetidos
  propietario-tanda-activo, 3.485 resultados incluidos, 2.946 por
  encima de uno por grupo, cuatro propietarios. Los 539 presentan
  valores distintos de params_tecnicos y fechas de ejecucion distintas;
  391 tienen intervalos distintos. Multiplicidad: 135 grupos de dos,
  uno de cuatro, uno de seis, 11 de siete y 391 de ocho.
  Fechas extremas: 27/07/2026 a 16/11/2026; ultima ejecucion por mes:
  agosto 47, octubre uno, noviembre 491. Ninguno desde 24/11/2026.
  No demuestra duplicados eliminables ni la causa de la agrupacion;
  la ausencia de casos recientes se limita a los datos conservados.
  Preservar todos los resultados y trades; proponer investigacion
  independiente en la linea SQL y registrar en roadmap al cierre.
  El CSV reproduce fielmente el contenido existente.
- Bloque D en curso, sin discrepancias en las pruebas ejecutadas.
  D.1: git diff --name-status 43f7f13 solo muestra el handoff.
  D.2: comprobacion local reproducible de 88.511 filas sumadas
  (24 + 4.840 + 83.647; no necesariamente operaciones distintas).
  219.839 calculos disponibles: PER 66.632, desviacion PER 51.069,
  MoS 51.069 y Full_Ratio 51.069; cero diferencias. Cero valores
  numericos invalidos, PER no positivos o estados incoherentes.
  D.3.1-D.3.2: revisado trade_enrichment.py completo y llamada
  _new_trade_enricher en main_bp.py. Fuentes locales examinadas:
  Data_Files/Fundamentals/SYMBOL.csv (EPS, punto y coma) y
  Data_Files/SYMBOL_1d_MAX.csv (precios, coma). Falta confirmar
  definicion efectiva de DATA_FILES_BASE_PATH.
  D.3.3: verificador separado, sin importar TradeEnricher, ejecutado
  sobre Mi_Tanda_61 (2).csv y Mi_Tanda_96 (2).csv: 4.864 filas,
  91 activos, 4.864 reconstrucciones unicas; cero discrepancias
  en 14 campos por fila (ocho metricas y seis de trazabilidad,
  incluido estado), incluidos valores ausentes.
  Disponibles por metrica, tanda 61/96: EPS 18/4372, LTM 0/4329,
  crecimiento 0/4295, PER 0/4095, PER M5Y, desviacion, MoS y
  Full_Ratio 0/3085 cada uno. No se comparo Fund_Observaciones.
  El verificador reproduce las reglas revisadas; no acredita por
  si solo la validez economica ni versiones historicas point-in-time.
  D.4-D.6 parciales: ampliar validacion temporal y casos limite.
  Las comprobaciones preliminares de fechas exportadas deben
  reproducirse localmente si se requiere evidencia adicional.
- Bloque E parcial: NVDA y SAN.MC con ambas fuentes; SAN sin EPS,
  ANSS sin precios y FLT sin EPS y con cinco nombres de columna
  duplicados en precios (Close, High, Low, Open, Volume).
  No corregir fuentes reales; verificar estados, observaciones y
  errores inducidos con fuentes aisladas. Sin ERROR_FUENTE en
  las tres exportaciones examinadas; caso FLT aun por reproducir.
- Bloque H: tiempos manuales aproximados de nuevas descargas:
  tanda 61 casi inmediata, tanda 96 20 s, global 60 s.
  Referencia individual anterior 8 s; no atribuir diferencia a regresion
  sin medicion controlada. Pico de memoria y concurrencia pendientes.
- Bloques F (permisos/aislamiento) y G (consumidores externos) pendientes
  de validacion integral, aunque existe cobertura automatizada previa.
- Punto de reanudacion: D.3.3, extender el verificador separado
  de la conversacion al HISTORIAL_GLOBAL_SISTEMA (3).csv (83.647
  filas), conservando el algoritmo y comprobaciones de las tandas.
  Revisar antes sus limitaciones (rutas, casos extremos y cambios
  de fuentes); conservar el bloque Python de la conversacion.
  Completar D.4-D.7 y E, despues F, G y H. Usar copias o fuentes
  sinteticas para concurrencia y errores, sin alterar caches reales.
  No iniciar nuevos backtests. Reconfirmar Git y stashes al retomar.
  No se requiere repetir esta noche las pruebas ya superadas.
- Intercambios por Descargas; preferir informes agregados locales sin
  datos personales, secretos ni configuraciones ajenas. Conservar
  formulas, motor, estrategias, resultados y contrato CSV sin cambios
  salvo aprobacion expresa. Sin impacto funcional esperado sobre los
  resultados de las estrategias por esta fase de validacion.
- No se han realizado cambios de codigo, commits, push, merge ni
  despliegues en esta fase. TradingCorePro no intervenido.
  Segunda actualizacion instalada y revisada: 110 lineas acumuladas
  anadidas respecto a 43f7f13, ninguna eliminada, git diff --check
  sin errores (aviso LF/CRLF). Unico archivo modificado segun ultima
  revision: docs/PROJECT_HANDOFF.md. Tercera revision preparada
  para cierre de sesion; instalar y verificar localmente antes de
  cualquier commit documental expresamente autorizado.
  No cerrar FUND-01A.5 ni desplegar a produccion.

## FUND-01A.4 - Ayudas y Manual de Usuario validados en ENVY (03/12/2026)

- Rama `feature/deduplicacion-tandas`; HEAD comprobado `a97a4ef`.
  Cambios locales pendientes de commit autorizado; dos stashes preservados.
- Incrementos A y B: ayudas contextuales individual y global administrativa,
  con las 26 columnas fijas y diccionario de 271 claves dinamicas de la
  muestra real (297 columnas globales), organizado en 12 familias.
- Manual de Usuario actualizado: apartados 24.1 y 24.2; definiciones,
  unidades, formulas, ejemplos, interpretacion, valores ausentes y limites.
  Claves historicas, internas o de efecto no acreditado identificadas.
  El inventario dinamico es una muestra, no un esquema fijo.
- Archivos funcionales de presentacion: `_tab_historial.html`,
  `_help_csv_exports.html` y `_help_csv_dynamic.html` bajo templates de
  BacktestWeb. Pruebas: `tests/web/test_csv_export_help.py`.
- ENVY: 6 pruebas especificas en 0,21 s y 506 generales en 11,68 s.
  Validacion visual de las seis comprobaciones finales confirmada por el
  usuario: ayudas, familias desplegables, manual y visibilidad por rol.
  El manual es consultable por usuarios normales; descarga y ayuda global
  siguen reservadas a administradores.
- Revision del ZIP de cierre: 9 archivos, integridad correcta, 271 nombres
  dinamicos unicos presentes tambien en el manual. `git diff --check`
  sin errores comunicados; aviso LF/CRLF informativo.
- Sin cambios en motor, estrategias, formulas, rutas, SQL, datos ni
  contrato de exportacion. Sin impacto funcional esperado sobre resultados.
  Persisten limites de reconstruccion historica y claves no acreditadas.
- Pendiente consolidar los cambios mediante commit expresamente autorizado.
  Siguiente: FUND-01A.5, validacion integral en ENVY, incluida compatibilidad
  de consumidores externos, concurrencia de actualizaciones y regresion
  de exportaciones. No se ha acreditado todavia esa validacion integral.
- TradingCorePro sin modificaciones en este incremento; sin push ni despliegue.

## FUND-01A.4-A - Ayudas contextuales validadas en ENVY (03/12/2026)

- Rama feature/deduplicacion-tandas; HEAD de referencia a97a4ef.
- Linea base: 500 pruebas superadas en 11,70 s.
- Incorporadas ayudas contextuales para ambas exportaciones CSV.
- Documentadas las 26 columnas fijas, formulas, unidades,
  ejemplos, estados, antiguedad y limitaciones historicas.
- Archivos afectados:
  - scenarios/BacktestWeb/templates/_tab_historial.html
  - scenarios/BacktestWeb/templates/_help_csv_exports.html
  - tests/web/test_csv_export_help.py
- Pruebas especificas: 4 passed.
- Regresion general: 504 passed.
- Validacion visual satisfactoria de ambas ayudas.
- Usuario normal: ayuda individual disponible; descarga y ayuda
  global administrativa no visibles.
- Reinicio controlado de BacktestWeb en ENVY.
- git diff --check sin errores comunicados en archivos rastreados.
- Sin cambios en formulas, motor, estrategias, resultados
  ni contrato de exportacion.
- Inventario real: 297 columnas globales, incluidas 271 dinamicas.
- Cambios locales pendientes de commit autorizado.
- Ambos stashes preservados.

Siguiente: FUND-01A.4-B, diccionario de parametros dinamicos,
Manual de Usuario, pruebas de cobertura y validacion funcional.

TradingCorePro permanece sin modificaciones. Sin push ni despliegue.

## FUND-01A.3 - Integracion consolidada en ENVY (03/12/2026)

- Rama `feature/deduplicacion-tandas`; commit funcional autorizado
  `beb3aecf9c87dbddbede781055a90deb89638526` (FUND-01A.3).
  Arbol limpio confirmado tras el commit. Referencias anteriores:
  `84f8052` (rectificacion del contrato) y `55b86ae` (modulo auxiliar).
  Reconfirmar Git y stashes al iniciar la siguiente sesion;
  no se han autorizado push ni operaciones sobre stashes.
- Contrato definitivo aprobado: ampliar las dos exportaciones existentes,
  sin nuevas rutas, botones ni nombres. Sustituye tanto la descarga
  independiente inicial como la posterior propuesta de 34 columnas fijas.
- Individual: 26 columnas (11 originales + 15 fundamentales).
  Global admin: 26 columnas fijas + todos los parametros tecnicos
  dinamicos preexistentes, ordenados antes de las 15 fundamentales.
  En la muestra real: 271 parametros dinamicos y 297 columnas totales.
- Ocho metricas: EPS_Diluido, LTM_EPS, LTM_EPS_Pct, PER, PER_M5Y,
  PER_vs_M5Y_Pct, MoS, Full_Ratio.
- Siete campos de trazabilidad: Fund_Fecha_Publicacion, Fund_Proveedor,
  Fund_Antiguedad_Dias, Fund_Estado, Fund_Observaciones,
  Fund_Precio_Referencia, Fund_Fecha_Precio.
- Los ocho campos de trazabilidad restantes siguen disponibles en el
  modo detallado interno, no en los CSV. TradeEnricher conserva el modo
  completo por defecto (23 campos); ambas rutas usan `detailed=False`
  (15 campos, sin construir el contexto JSON detallado). Una instancia
  por descarga, sin compartir caches entre peticiones.
- Se preservan las formulas, controles temporales, advertencias, filas,
  permisos y columnas originales. Los datos ausentes quedan vacios.
  Sin cambios en estrategias, motor, esquema SQL ni fuentes locales;
  sin consultas externas ni dependencia del filtro fundamental.
- Archivos del incremento: `trading_engine/fundamentals/trade_enrichment.py`,
  `scenarios/BacktestWeb/routes/main_bp.py`,
  `tests/unit/test_trade_enrichment.py` y
  `tests/web/test_trade_enrichment_export.py` (nuevo).
- Pruebas ENVY: 75 especificas en 4,17 s; 500 generales en 13,68 s.
  `git diff --check` sin errores comunicados; avisos LF/CRLF informativos.
- Reinicio controlado mediante stop_web.bat y start_web.bat: web 5001
  y PostgreSQL propio 5433 operativos; sin intervenir en AutoPromjet 5432.
- Validacion individual (tanda 96): 4.840 filas, 26 columnas, 3.158.923
  bytes; 3.085 reconstrucciones completas, 1.287 parciales y 468 sin datos.
  Comparacion de las dos versiones de 26 columnas: 121.000 valores
  identicos y 4.840 diferencias exclusivamente en Usuario. El codigo
  preexistente identifica ahi al usuario de sesion, no necesariamente
  al propietario cuando descarga un administrador; el global identifica
  al propietario. No se cambia esta semantica en FUND-01A.3.
- Validacion global: 83.647 filas, 297 columnas, 154.361.924 bytes;
  sin cabeceras exactamente duplicadas ni filas de ancho incorrecto.
  47.984 completas, 19.812 parciales, 15.851 sin datos; cero ERROR_FUENTE.
  Los dos CSV globales de 15 campos fundamentales tienen SHA-256 identico.
  La validacion estructural no implica ausencia de colisiones futuras
  de nombres dinamicos; END_DATE y end_date ya coexisten en la muestra.
- Rendimiento observado, aproximado: individual 11 s / 47,37 MB
  inicialmente; 8 s / 3,16 MB con 26 columnas (reduccion de tamano 93,33 %).
  Tras omitir el contexto detallado, tiempo individual similar (8 s)
  y global similar (algo mas de un minuto). No se acredita mejora
  adicional de latencia ni ahorro de memoria medido. No continuar
  optimizando sin perfilar los cuellos de botella.
- Mantener las limitaciones de reconstruccion historica: no son
  instantaneas originales verificadas. Pendiente validacion integral,
  incluida concurrencia de actualizaciones de caches. Revisar en otra
  linea la privacidad de parametros preexistentes como destinatario_email.

Estado: integracion y pruebas funcionales de FUND-01A.3 completadas
segun las comprobaciones realizadas; consolidado en `beb3aec`.
Siguiente: FUND-01A.4, ayuda
contextual para ambas descargas y Manual de Usuario (columnas fijas,
parametros dinamicos, definiciones, unidades, formulas, ejemplos,
interpretacion, ausencia y limites; compatibilidad con consumidores
externos). Despues FUND-01A.5, validacion integral en ENVY.
TradingCorePro permanece sin modificaciones; despliegue solo autorizado.


## FUND-01A.2 - Modulo auxiliar validado (03/12/2026; registro historico)

- Referencia ENVY: rama feature/deduplicacion-tandas,
  HEAD 491b8f8 (contrato FUND-01A aprobado).
- Nuevos archivos:
  trading_engine/fundamentals/trade_enrichment.py
  tests/unit/test_trade_enrichment.py
- Clase TradeEnricher, independiente de Flask y PostgreSQL.
  Reconstruccion fundamental de solo lectura y reutilizacion
  de fuentes y resultados durante una exportacion.
- Implementadas las 23 columnas adicionales del contrato,
  incluyendo ocho metricas y quince campos de trazabilidad.
- Conservadas las formulas y redondeos vigentes.
- Continuidad trimestral aproximada: 70-110 dias.
- Antiguedad maxima del precio: siete dias naturales.
- Seleccion de proveedor: ultimo periodo disponible,
  mayor continuidad y prioridad Yahoo en caso de empate.
  Sin mezclar series de proveedores.
- Advertencias EPS: hasta 120 dias sin aviso adicional;
  121-180 poco reciente; 181-365 desactualizado;
  mas de 365 muy desactualizado. No eliminar valores antiguos.
- Motivos diferenciados de ausencia del PER y clasificacion
  ERROR_FUENTE cuando no hay metricas y existe error de fuente.
- Pruebas iniciales: 44 especificas y 469 generales.
- Validacion real inicial: 32 reconstrucciones,
  ocho completas, diez parciales y catorce sin datos.
  Tiempo inicial: 0,364 segundos.
- Tras las mejoras: 57 pruebas especificas en 1,49 s
  y 482 pruebas generales en 13,62 s, todas superadas.
- Validacion real final: 13/13 comprobaciones correctas.
  SAN.MC: antiguedad y LTM ausente.
  ANSS: ausencia de precios.
  FLT: ERROR_FUENTE.
  SAN: SIN_DATOS.
  NVDA: ocho metricas conservadas.
- Sin cambios en estrategias, motor, esquema SQL ni caches.
- Persisten las limitaciones de versiones historicas EPS,
  equivalencia de reportedEPS, moneda, base por accion,
  ajustes retrospectivos y fechas de ejecucion no acreditadas.
- Pendiente validar rendimiento y tamano del CSV en tandas
  grandes, asi como actualizaciones concurrentes de caches.

Estado: FUND-01A.2 validado funcionalmente en ENVY.
Consolidado posteriormente en 55b86ae.
Siguiente paso en aquel momento: FUND-01A.3, integracion de la descarga
en BacktestWeb, preservando exportaciones y permisos.
Ayuda contextual y Manual de Usuario siguen pendientes.
TradingCorePro no modificado.


## FUND-01A - Contrato aprobado (03/12/2026)

- Estado: en desarrollo. Diagnostico completado y contrato
  tecnico aprobado por el responsable.
- ENVY-JUANTXU: rama feature/deduplicacion-tandas,
  HEAD 44e5a76, arbol limpio, dos stashes preservados,
  Python 3.13.7 y 425 pruebas superadas en 13,34 s.
- Diagnostico: 164 activos con EPS, 12.708 registros
  (12.650 Alpha Vantage y 58 Yahoo).
  Once periodos multiproveedor, siete con distinto EPS.
  Todos los registros tienen fechas de publicacion y actualizacion.
  Las actualizaciones son posteriores a la publicacion.
- Anomalias: dos publicaciones anteriores al cierre fiscal
  en COST y 122 coincidentes con el cierre fiscal.
  No corregir automaticamente los datos originales.
- Cobertura consecutiva aproximada: 118 activos con cuatro
  y cinco trimestres; 117 con al menos 23.
- Precios: 471 historicos diarios, 470 con estructura
  estandar y FLT con columnas duplicadas.
  ANSS dispone de EPS pero no de precios diarios.
  163 activos tienen ambas fuentes.
- Valoracion global: 1.056.970 filas, 117 activos,
  datos hasta 10/11/2026. Usar como referencia comparativa,
  no como fuente principal de reconstruccion.
- Cinco archivos Q0/Q3 fuera de la carpeta legacy:
  excluir del enriquecimiento y conservar intactos.

### Contrato inicial aprobado (historico)

La modalidad de descarga y el numero de columnas exportadas quedan
sustituidos por el contrato definitivo FUND-01A.3 al inicio del documento.
Las reglas de calculo y disponibilidad temporal se mantienen.

- Nueva descarga independiente de CSV enriquecido por tanda.
  Conservar exactamente la descarga original y la global admin.
- Una fila por registro operativo, con 34 columnas:
  las 11 originales y 23 nuevas.
- Metricas: EPS_Diluido, LTM_EPS, LTM_EPS_Pct, PER,
  PER_M5Y, PER_vs_M5Y_Pct, MoS y Full_Ratio.
- Trazabilidad: Fund_Fecha_Referencia, Fund_Periodo_Fiscal,
  Fund_Fecha_Publicacion, Fund_Proveedor, Fund_Origen,
  Fund_Actualizado_UTC, Fund_Antiguedad_Dias, Fund_Estado,
  Fund_Observaciones, Fund_Reconstruido_UTC,
  Fund_Proveedores_Calculo, Fund_Contexto,
  Fund_Precio_Referencia, Fund_Fecha_Precio,
  Fund_Fuente_Precio.
- Reconstruccion desde EPS normalizado y precios diarios locales.
  Sin consultas externas, escrituras en cache ni cambios SQL.
  Independiente de la activacion del filtro fundamental.
- Corte temporal: publicaciones y precios diarios anteriores
  al dia operativo registrado. Excluir publicaciones del mismo
  dia si no existe disponibilidad horaria acreditada.
- LTM EPS: cuatro trimestres consecutivos.
  LTM EPS Pct: variacion entre dos LTM consecutivos.
  PER M5Y: veinte PER trimestrales consecutivos validos,
  con precios del cierre fiscal o sesion anterior.
  Comprobar la disponibilidad de todos los EPS dependientes.
- Conservar formulas y redondeos vigentes con controles
  adicionales exclusivos de la exportacion.
  No mezclar proveedores sin equivalencia justificada.
- Estados: RECONSTRUIDO_COMPLETO, RECONSTRUIDO_PARCIAL,
  SIN_DATOS y ERROR_FUENTE.
  Los datos ausentes se exportan vacios con motivo.
- Identificar las reconstrucciones y sus limitaciones:
  revisiones de EPS, ajustes retrospectivos de precios,
  moneda, base por accion y fecha operativa registrada.
  No afirmar disponibilidad historica de versiones no acreditadas.
- Ayuda contextual y Manual de Usuario para las 34 columnas:
  definicion, unidad, formula, ejemplo, interpretacion,
  ausencia y limitaciones.
- Sin cambios en estrategias, motor ni resultados.
  Preservar permisos y aislamiento entre usuarios.

### Plan de implementacion

1. FUND-01A.1: registrar diagnostico y contrato.
2. FUND-01A.2: modulo auxiliar y pruebas unitarias offline.
3. FUND-01A.3: integracion de descarga y pruebas web.
4. FUND-01A.4: ayuda contextual y Manual de Usuario.
5. FUND-01A.5: validacion integral en ENVY y documentacion.

Siguiente paso en aquel momento: implementar FUND-01A.2.
Pendiente: pruebas especificas, regresion completa y
validacion funcional. Produccion no verificada ni modificada.
Despliegue posterior exclusivamente con autorizacion expresa,
revision de divergencias y procedimiento de reversion.


## FUND-01 — cierre de diagnóstico y alcance (03/12/2026)

- ENVY-JUANTXU: rama `feature/deduplicacion-tandas`, HEAD `90f46a25d7cc7d630b75790b7e7fad92d6b812a3`, árbol limpio y dos stashes preservados en la comprobación inicial. Python 3.13.7; `python -m pytest -q`: 425 passed en 17,47 s.
- Evidencia: `TradingCore_FUND01_diagnostico.zip` del mismo commit, 140 archivos seleccionados y diagnóstico agregado local; 169 CSV en carpeta normalizada, 164 con EPS, 12.708 registros EPS, 47 activos con último cierre fiscal de más de 180 días, 55 CSV legacy, 1.056.970 filas de valoración. Bootstrap: 117 completed, 13 no_data, 3 quota_blocked, 1 partial. Sin errores de lectura comunicados. No se verificaron valores originales, calendarios fiscales, revisiones de proveedores ni causalidad exhaustiva.
- Alcance aprobado: FUND-01A, enriquecer CSV de operaciones de compra/venta con fundamentales existentes para análisis manual; conservar columnas y resultados, independencia del filtro fundamental. Ayuda contextual y Manual de Usuario para todas las columnas (definición, unidad, fórmula aplicable, ejemplo, interpretación, ausencia y límites).
- Diseño inicial a validar: exportación individual de tanda, módulo auxiliar de solo lectura y reconstrucción histórica al descargar; sin consultas externas, sin cambios SQL ni nuevas métricas previstos. Identificar reconstrucciones y dejar vacíos los valores cuya disponibilidad temporal no pueda justificarse. Revisar fechas, revisiones, discontinuidades, equivalencia de proveedores y permisos antes de implementar.
- Cada incremento funcional debe desplegarse y validarse en TradingCorePro tras validación en ENVY y autorización explícita; verificar divergencias entre entornos, respaldos/reversión y preservar datos/configuración. FUND-01 no modifica funcionalidad y no requiere despliegue.
- Siguiente acción: nueva conversación FUND-01A; comprobar Git y pruebas, revisar exportación y acordar contrato técnico/temporal antes de editar código. Producción no verificada en esta sesión; sin despliegue ni push.

## Planificación vigente — 03/12/2026

- Prioridades acordadas: FUND (fundamentales), MOTOR (motor), SQL (recuperación), SCHED (scheduler), RET (retención). MANT conserva rendimiento, observabilidad y mantenimiento como línea revisable.
- Fuente canónica de planificación: [Plans/ROADMAP.md](Plans/ROADMAP.md). Prevalece sobre las recomendaciones históricas de este handoff. Desarrollo incremental: primera entrega útil, validación, documentación y posibilidad de pausar y retomar por ID. No esperar al cierre de toda una línea para considerar despliegues autorizados.
- Último cierre Git comunicado y verificado: `a9db478`, rama `feature/deduplicacion-tandas`, cero cambios pendientes, dos stashes conservados, 425 pruebas en 16,42 s. No asumir que sigue vigente. Commits finales: `52182bc` y `a9db478`; sin push ni cambios de producción.
- Próxima conversación: FUND-01A, CSV de operaciones enriquecido con fundamentales. Consultar también [convenciones](Index/CONVENCIONES_DOCUMENTACION.md) e [impacto funcional](Summaries/IMPACTO_FUNCIONAL_EVOLUCION_TRADINGCORE.md). Actualizar ambos registros de seguimiento (plan y handoff) tras cada incremento; sincronizar las copias compartidas de ChatGPT manualmente.

## Punto de continuidad vigente — 02/12/2026 (ENVY-JUANTXU)

**Este punto actualiza el estado de trabajo sin borrar los hitos historicos inferiores, que corresponden a fechas y entornos anteriores.** Fuente de verdad: repositorio local en ENVY-JUANTXU; esta revision incorpora el cierre de migracion y limpieza del 02/12/2026.

- Entorno de desarrollo/pruebas: ENVY-JUANTXU, `C:\Users\juant\Proyectos\Python\TradingCore`; servidor web en `127.0.0.1:5001`, PostgreSQL de desarrollo en puerto 5433. Produccion `TradingCorePro` no modificada.
- Rama/HEAD verificados antes del cierre documental de limpieza: `feature/deduplicacion-tandas` / `bd81466`. Pendientes en ese punto: `.gitignore` modificado e informe historico sin seguimiento. Reconfirmar HEAD, estado y ambos stashes tras los commits finales; no asumir que el arbol esta limpio.
- Ultima suite completa ejecutada en ENVY-JUANTXU: `python -m pytest -q` -> **425 passed in 16.42s** (02/12/2026, tras archivado, consolidacion de historial/scheduler y ajustes de `.gitignore`). Referencia del cierre EMA: 425 passed in 10.37s. Secuencia: 393 de referencia anterior, 406 tras pruebas de linea base, 419 tras unificacion (+13) y 425 tras corregir etiqueta de historial (+6).
- **EMA unificada para nuevas configuraciones**: se elimino del formulario el selector Clasico / v2 / v3 y se expone una unica estrategia denominada EMA, basada en la semantica de EMA v3: condiciones ON/OFF, Senales OR y Filtros AND independientes para compra y venta, 18 condiciones por lado (6 visibles + 12 avanzadas), parametros temporales, umbrales, ayudas y resumen logico. Se conservan `ema_config_version=3` y las claves `ema_v3_*` como contrato interno. No se modifico el motor EMA en el parche de unificacion.
- Archivos modificados mediante `apply_ema_unificacion.py`: `scenarios/BacktestWeb/templates/_tab_ema.html`, `templates/index.html`, `routes/main_bp.py`, `routes/config_helpers.py`, `tests/unit/test_ema_unificacion_referencia.py`; nueva prueba `tests/unit/test_ema_unificacion_contrato.py`. Respaldo: `_backup_ema_unificacion\20261202_003251_237967`.
- Guardado/carga JSON comprobados visualmente: 25/175, activaciones y roles por lado, expresiones logicas. En la nueva exportacion permanecen los valores operativos `ema_v3_*`; se detectaron diferencias en claves legacy no operativas (algunas `ema_v2_*` y `ema_slow_minimo`). **No interpretar sin auditoria las configuraciones historicas clasicas/v2 como EMA unificada.** Mantener compatibilidad del motor heredado hasta una decision especifica.
- Regresion real controlada: tanda 60 (antes, 01/12/2026 23:24) frente a tanda 61 (despues, 01/12/2026 23:38), usuario `juan`, 1d, cinco activos `SAN.MC`, `SAN`, `ACS.MC`, `ACX.MC`, `ANA.MC`, EMA 25/175, BE activo, posicion inicial de diagnostico desactivada. **Ambas:** rentabilidad media -4,69 %, 12 operaciones completas (24 registros compra/venta); desglose SAN.MC -6,45 % (5), SAN -6,00 % (3), ACS.MC 0 % (0), ACX.MC -11,00 % (4), ANA.MC 0 % (0). Las comparaciones comunicadas de CSV indican identidad de los registros operativos salvo identificador de tanda. La equivalencia se limita a este escenario observado, no prueba todos los casos ni ausencia de sesgo temporal.
- Incidencia solucionada: la nueva tanda se mostraba `BASE | BE (1d)` aunque ejecutaba EMA. `_build_strategy_short_title()` en `scenarios/BacktestWeb/routes/helpers.py` detectaba solo flags EMA clasicos. `apply_ema_titulo.py` amplio el reconocimiento a condiciones EMA actuales habilitadas; nueva prueba `tests/unit/test_ema_titulo_unificado.py`; respaldo `_backup_ema_titulo\20261202_004552_369213`. Tras reiniciar BacktestWeb, **captura de Historial SQL valida `EMA | BE (1d)`** en tanda 61 y anteriores, sin reescritura SQL.
- En el arranque se identificaron dos procesos Python relacionados con BacktestWeb (PIDs 34280 y 40020); 40020 escuchaba en puerto 5001, se detuvo y el puerto quedo libre; se inicio una nueva instancia sin reloader. No asumir que el PID 34280 haya desaparecido ni iniciar varias instancias sin comprobar puertos/procesos.
- **Commits locales autorizados en la conversacion EMA:** `b3ece43`, `ab7b171`, `525e6c3`. Sin push ni despliegue. El 02/12/2026 se reconfirmaron HEAD, ambos stashes y `git diff --check` sin errores (aviso LF/CRLF).

**Proximos pasos, por separado:** retencion automatica por defecto de cinco tandas, editable por usuario y sin borrado retroactivo ni perdida de preferencias; revisar primero la implementacion existente. Auditoria separada de tiempo/precio de ejecucion, casos extremos de EMA, configuraciones historicas y scheduler cuando se prioricen.

---

## Cierre técnico de migración HP250 → ENVY — 02/12/2026

### Objetivo y entornos
- ENVY-JUANTXU es el laboratorio independiente de desarrollo y pruebas de TradingCoreOld, no un sustituto de producción. Ruta `C:\Users\juant\Proyectos\Python\TradingCore`.
- TradingCorePro en DESKTOP-1A1F26I queda intacto; HP250-ELENA permanece como respaldo de origen, con TradingCore detenido al finalizar la transferencia. No se ha reconfirmado su estado posteriormente.
- Transferencia del directorio completo, incluido `.git`, mediante TAR con SHA-256 coincidente en origen y destino. Se conservaron los cambios locales y los dos stashes.
- En ambos equipos se conservaron `TradingCore_migracion.tar`, `TradingCore_backup_20261124_234813.sql` y `requirements_migracion.txt` en el directorio de usuario. Contienen datos privados; no compartir ni incorporar a Git. El respaldo SQL lógico no se ha probado mediante restauración.
- Python 3.13.7 y 106 paquetes reproducidos a partir del inventario real; `pip check` correcto y comparación de inventarios sin diferencias. Entorno nuevo `.venv`; copia antigua `.venv_hp250` conservada durante la migración.
- PostgreSQL embebido 16.11, `data_pg`, puerto 5433; copia física con origen detenido limpiamente. Acceso SQL verificado en ENVY: `trading_db` de 1024 MB, 14 usuarios, 656 símbolos, 5663 resultados y 87945 trades en la comprobación inicial. No son recuentos actuales ni una comparación fila a fila con origen.

### Validaciones
- HP250: referencia histórica 393 passed en 33.24 s. ENVY tras migración: 393 passed en 15.20 s, con PostgreSQL detenido. Posteriormente, en la conversación EMA: 425 passed en 10.37 s y regresión real de tandas 60/61 documentada arriba.
- `start_web.bat` y `stop_web.bat`: puerto 5001 en ENVY, 5000 en otros equipos; escucha web local 127.0.0.1 en ENVY, comportamiento anterior en otros equipos.
- El 02/12/2026 se verificó un ciclo arranque/parada: códigos 0, `/login` HTTP 200, PostgreSQL de TradingCore en 5433, liberación de 5001/5433 y ningún proceso residual detectado tras parada. AutoPromjetPostgreSQL permaneció activo en 5432 con PID 22928 durante ambas pruebas. Su web en 5000 estaba detenida; no se probó la coexistencia simultánea de ambas webs.
- Scheduler: tarea programada `Backtest` deshabilitada, ningún proceso Python del scheduler detectado antes ni después del arranque; PID/JSON heredados del 16/11/2026 conservados. No activar ni ejecutar `--ahora` sin revisión de configuración y destinatarios. No se ha auditado exhaustivamente todo mecanismo de inicio automático.
- El lanzador comprueba disponibilidad del puerto SQL, no identidad inequívoca del clúster antes de arrancar; la comprobación manual `pg_ctl status -D data_pg` sí identificó el clúster local. La dirección Tailscale histórica de otros equipos requiere revisión si se usa.

### Git y continuidad
- Rama `feature/deduplicacion-tandas`, HEAD `525e6c3` comprobados el 02/12/2026. Dos stashes intactos: `WIP cambios locales inesperados tras handoff` y `WIP cambios inesperados rutas scheduler`.
- Siete archivos rastreados pendientes antes de esta actualización: `scenarios/BacktestWeb/routes/backtest_status.py`, `scenarios/BacktestWeb/templates/_sidebar.html`, `_tab_historial.html`, `_tab_scheduler.html`, `index.html` (estos cuatro últimos bajo templates), `start_web.bat`, `stop_web.bat`. Sin staged; `git diff --check` correcto salvo aviso LF/CRLF. Preservar datos y artefactos sin seguimiento.
- Commits locales autorizados de migración: `9384741` (lanzadores) y `323776e` (documentación). Sin push. Los tres commits de EMA/posición inicial/documentación pertenecen a otra conversación.
- El cierre técnico del laboratorio está validado y la documentación de migración fue instalada y versionada. Posteriormente se observó BacktestWeb en 5001 y PostgreSQL en 5433 y se validaron las vistas de historial y scheduler. No se recibió la salida del último reinicio solicitado; comprobar servicios antes de nuevos arranques.
- Pendientes no bloqueantes: restauración de respaldo SQL en entorno aislado, auditoría del scheduler y correo, coexistencia de ambas webs, verificación específica de VS Code y equivalencia histórica entre equipos con datos y parámetros idénticos. No confundir la regresión EMA dentro de ENVY con comparación HP250/ENVY.
- Al iniciar nuevas conversaciones, usar documentación local vigente y verificar Git, stashes y pruebas. Se pueden agrupar comandos de consulta del mismo contexto cuando el usuario lo solicite, manteniendo revisión previa de cambios. No desplegar a producción sin autorización y validación específica.

---

## Limpieza y consolidación del repositorio — 02/12/2026

- Se trasladaron 36 elementos (27 en L1 y 9 en L2), equivalentes a 53 archivos inicialmente sin seguimiento, además de residuos ignorados. No se eliminaron definitivamente archivos. El archivo externo es `C:\Users\juant\Proyectos\Python\TradingCore_Archivo`; contiene paquetes, parches, instaladores, notas, respaldos, ZIP de datos, entorno antiguo y residuos de compilación. No compartirlo íntegramente.
- Registros de recuperación en esa carpeta: `plan_archivado_20261202_185156.csv`, `movimientos_20261202_185156.csv`, `plan_archivado_L2_20261202_185317.csv`, `movimientos_L2_20261202_185317.csv`. Los respaldos EMA citados en secciones anteriores están ahora bajo `Respaldos_desarrollo`; `.venv_hp250` bajo `Entornos_antiguos`. Se preservaron `.venv`, `Data_Files`, `data_pg`, `pgsql`, configuraciones y resultados operativos. `Laboratorio` y `Utils` contenían exclusivamente residuos de compilación comprobados y se archivaron.
- Se restauraron únicamente dos diferencias de formato en `routes/backtest_status.py` y `templates/_sidebar.html`. El historial compacto se consolidó en `d416c5b`: número de activos, símbolos en ayuda emergente, detalle individual, acciones de configuración y exportación verificadas por el usuario; no se probó borrado. Se corrigieron BOM e indentación.
- Scheduler: `bd81466` consolida la retirada de botones manuales y consultas de monitorización cada 15 s cuando la vista está visible. Se observaron cuatro respuestas HTTP 200, con un intervalo de 30 s cuya causa no se determinó. La suspensión con pestaña oculta no se verificó empíricamente. La retirada de botones no deshabilita endpoints; no activar scheduler ni correo antes de auditarlos. El estado `crashed`, cuatro jobs registrados y fecha 16/11/2026 pueden ser datos heredados, no evidencia de ejecución actual.
- `.gitignore`: capitalización `Data_Files/Backtest_config/**/*.json`, exclusión explícita `.pytest_cache/` y `/Data_Files/*.zip`; reglas verificadas con `git check-ignore`. No se amplió la exclusión global de CSV. No se añadió regla para `.venv_hp250/`, ya archivado.
- Suite final comunicada: **425 passed in 16.42s**. No implica cobertura universal ni auditoría completa del motor/scheduler. `docs/Informe_auditoria_TradingCore.md` se conserva como diagnóstico histórico de `9bca38b`, no como evaluación vigente.
- Evolución de cambios pendientes: 59 → 11 → 6 → 4 → 3 → 1; tras editar `.gitignore`, dos pendientes antes de esta actualización documental. Objetivo de cierre: commits específicos autorizados, `git status --porcelain` vacío y ambos stashes preservados. Confirmar con salida real de Git; no consignar un hash de commit futuro en este documento.
- Política de mantenimiento: guardar paquetes de instalación y respaldos fuera del repositorio; mantener código, tests y documentación vigente versionados; no ocultar cambios de código con exclusiones ni borrar stashes para limpiar el contador. Siguiente desarrollo recomendado: retención de tandas, en conversación independiente, tras revisar la implementación existente.

---

## Cómo reanudar
Al retomar el proyecto:
1. leer este documento completo;
2. revisar `docs/ARCHITECTURE.md`;
3. ejecutar `git status`;
4. revisar `git log --oneline -5`;
5. ejecutar `python -m pytest -q`;
6. preservar el stash antiguo del scheduler hasta revisarlo de forma separada.

## Punto de control
- Commit: 836b839
- Suite: 261 passed
- Estado: funcionalmente validado
- Rama: main
- En el momento del handoff, `origin/main` estaba en `cdaff2a` antes del push final.

## Arquitectura fundamental vigente
- `Data_Files/Fundamentals` = caché normalizada global.
- `Backtesting/Run_Results/Global/FullRatio/FR_diario.csv` = valoración fundamental global.
- Lista de símbolos = por usuario.
- Parámetros MoS = por usuario.
- Resultados backtest = por usuario.
- Si la caché global aún no existe, se puede migrar desde FR legacy por usuario de forma determinista y deduplicada.
- Los FR legacy por usuario no se borran automáticamente.

## Flujo de proveedores
- Yahoo = actualización operativa.
- Alpha Vantage = bootstrap histórico.
- Estados: `completed`, `partial`, `quota_blocked`, `no_data`, `error`.
- `completed` no se vuelve a descargar.
- `quota_blocked` es reintentable.
- `partial` y `error` son reintentables.
- `no_data` es terminal hasta reset explícito.
- SAN.MC probado con Yahoo solamente.
- RTX probado con `quota_blocked`.
- AAPL / ABBV / AVGO / GOOG / NVDA completados.

## Dashboard fundamentales
- carga ligera < 1 s.
- sidebar compartido.
- selección de activos.
- actualizar.
- evaluar.
- actualizar y evaluar.
- valoración compartida entre usuarios.
- prueba multiusuario validada: un segundo usuario ve las métricas globales ya calculadas para los símbolos que tenga configurados, sin reevaluar.

## Decisiones importantes
- no recalcular FR por usuario.
- no duplicar caché fundamental.
- MoS calculado globalmente.
- MoS usado por estrategia como filtro configurable.
- Mantener/Desestimar no equivale a orden de trading.
- `reportedDate` obligatorio para uso histórico.
- no inventar fechas.

## Operativa servidor
- PostgreSQL: puerto 5433.
- Flask: puerto 5000.
- launchers de escritorio para arrancar/parar.
- `ALPHA_VANTAGE_KEY` debe estar disponible al proceso web.
- los `.bat` de escritorio pueden contener la clave real, pero están fuera del repo.
- no guardar secretos en Git.
- si una clave real ha sido expuesta fuera de un entorno seguro, rotarla.

## Tests relevantes
- `tests/web/test_fundamentals_dashboard.py`
- `tests/unit/test_fundamentals_full_ratio.py`
- `tests/unit/test_data_download_full_ohlcv.py`
- suite completa: 261 passed.

## Pendientes
1. simplificar botones: dejar `Actualizar y evaluar` como principal.
2. mejorar mensajes singular/plural.
3. explicar mejor `Sí / Parcial / No`.
4. revisar ayudas/tooltips finales.
5. revisar legacy Q0/Q3.
6. decidir retirada de `FR_diario.csv` legacy por usuario.
7. revisar stash antiguo scheduler por separado.

## No tocar sin revisar
- fórmulas PER / LTM / PER M5Y / MoS / Full Ratio.
- anti-look-ahead.
- bootstrap/provider flow.
- stash antiguo scheduler.

## Stash a preservar
- `WIP cambios inesperados rutas scheduler`

## Primera tarea recomendada al retomar
- revisar UX final del dashboard fundamental y simplificar acciones.

## Comandos de reanudación

```powershell
git status
git log --oneline -5
python -m pytest -q
```

---

# Actualización de continuidad — 22/11/2026

> **Estado verificado con salidas de PowerShell del usuario y la instantánea `TradingCore_codigo_actual.zip`.** Esta actualización no sustituye la validación del repositorio local en una sesión futura. Los apartados anteriores se conservan como referencia histórica; sus cifras de Git y pruebas corresponden a aquel punto de control.

## Punto de control más reciente

- Rama activa: `feature/deduplicacion-tandas`.
- `HEAD`, `main` y `origin/main`: `9bca38b` en el momento de la comprobación. No se habían creado commits adicionales en la rama.
- `git status`: 12 archivos rastreados modificados, sin cambios preparados para commit, y múltiples archivos sin seguimiento. Verificar de nuevo antes de editar.
- `git diff --stat`: 216 líneas añadidas y 103 eliminadas en 12 archivos rastreados; no incluye los archivos sin seguimiento.
- `python -m pytest -q`: **326 passed**, resultado comunicado por el usuario en su entorno, no ejecutado aquí.
- Stashes preservados: `stash@{0}` (`WIP cambios locales inesperados tras handoff`) y `stash@{1}` (`WIP cambios inesperados rutas scheduler`). La numeración podría cambiar: comprobar descripción antes de cualquier operación. No aplicarlos ni eliminarlos sin autorización.
- Durante la recuperación de contexto no se modificó el código del repositorio, no se realizaron commits ni push.

## Desarrollo local de tandas e historial

- `scenarios/BacktestWeb/DBStore.py`: `save_backtest_run(..., *, commit=True)` conserva el comportamiento individual por defecto; `save_backtest_batch()` intenta guardar todos los resultados de una tanda con una sola transacción.
- La reserva de `id_estrategia` es por usuario, basada en `MAX + 1`, protegida en PostgreSQL mediante `pg_advisory_xact_lock` por usuario. Investigar la eventual reutilización del ID tras borrar la tanda de mayor identificador, si el contrato exige unicidad histórica.
- `scenarios/BacktestWeb/Backtest.py` utiliza `save_backtest_batch(batch_entries, asignar_tanda_segura=True)`.
- Nuevo módulo `historial_retention.py`: consentimiento explícito `historial_retencion_autorizada`, validación del límite de 1 a 10 tandas, selección por fecha de ejecución y filtros SQL por usuario. El orquestador ejecuta la retención *después* del guardado confirmado, solo con activación y autorización.
- La revisión preliminar identificó un `except Exception` exterior al guardado en `Backtest.py` que registra el error y podría permitir continuar el cierre/notificación. Comprobar contrato de estados y cobertura de tests antes de proponer cambios.
- La conversación recuperada documenta validaciones históricas de aislamiento multiusuario y ausencia de trades huérfanos. No confundirlas con una auditoría actual de la base de datos.
- Archivos nuevos sin seguimiento del momento de control: `historial_retention.py`, `system_param_snapshot.py`, siete módulos de pruebas y `docs/Informe_auditoria_TradingCore.md`, además de parches y ZIP de datos que no deben introducirse automáticamente en Git.

## EMA — análisis pendiente, no implementación confirmada

- En `estrategia_system.py` la inicialización de `ema_fast_series` está condicionada por `ema_cruce_signal` y el período EMA rápido. Revisar si otros filtros necesitan esta serie aunque el cruce no esté habilitado.
- Analizar `Filtro_EMA.py`, `Logica_Trading.py` y `Calculos_Tecnicos.py` antes de definir nuevos requisitos.
- Ampliación propuesta: separación porcentual entre EMA rápida y lenta y evolución temporal de esa separación. Mantener diferenciadas las **señales OR**, los **filtros AND** y las **salidas técnicas**.
- No implementar, refactorizar ni desplegar EMA antes de cerrar especificación funcional y tests de regresión. El despliegue a producción quedó pospuesto.

## Fuentes recuperadas y límites

- La conversación extensa «Retomar TradingCore» fue recuperada desde HTML y exportada a `TradingCore_historial_extraido.md` y `.json` (915 turnos, 1.815 mensajes en la extracción). Conservar los originales como respaldo; el HTML podría no contener todos los adjuntos originales.
- `TradingCore_CONTINUIDAD_RECUPERADA_2026-11-22.md` resume antecedentes y decisiones de aquella conversación.
- `TradingCore_codigo_actual.zip` es una instantánea selectiva de 52 archivos proporcionada el 22/11/2026, **no** una sincronización automática con el repositorio local.
- `docs/ARCHITECTURE.md` continúa siendo referencia de los contratos arquitectónicos, pero puede necesitar revisión tras cerrar los cambios de historial.

## Nuevo procedimiento de trabajo acordado

1. **Un chat nuevo por funcionalidad** dentro del proyecto Tradingcore. Titularlo con el módulo, objetivo y etapa, para facilitar búsqueda y cierre.
2. **Repositorio local como fuente de verdad**: al empezar un chat comprobar, con un solo comando PowerShell cada vez, `git status`, `git log --oneline -5`, `git stash list` y `python -m pytest -q`. No asumir que el ZIP previo representa la versión actual.
3. Aportar al chat un **paquete de código relevante actualizado** cuando haga falta inspeccionar archivos completos. Excluir `.env`, claves, datos sensibles, entornos virtuales, respaldos de BD y lanzadores que incluyan credenciales. No copiar bloques línea por línea si podemos revisar una instantánea segura.
4. Tras cada hito técnico o decisión significativa, actualizar **`docs/PROJECT_HANDOFF.md`**: rama y commit comprobados, estado local, cambios, decisiones, pruebas, riesgos y próximo paso. Actualizar `ARCHITECTURE.md` solo si cambian contratos arquitectónicos.
5. Antes de cerrar el chat de una funcionalidad, dejar la documentación y el paquete relevante preparados para retomar. No borrar un chat original hasta comprobar que sus adjuntos y decisiones imprescindibles están preservados. La eliminación de un chat es irreversible.
6. No ejecutar operaciones destructivas de Git, aplicar stashes, hacer commits o push sin autorización. Preservar cambios locales inesperados.

## Próximos pasos recomendados

1. Revisar esta versión consolidada y, **solo con autorización expresa**, incorporar su contenido a `docs/PROJECT_HANDOFF.md` local sin sobrescribir trabajo inesperado.
2. Verificar que la funcionalidad de persistencia/retención satisface los contratos y pruebas, sin cambios innecesarios.
3. Abrir un chat específico para la ampliación EMA, acompañado del handoff actualizado y el código relevante, y definir requisitos antes de modificar archivos.

---

## Cierre de deduplicacion, persistencia atomica y retencion - 23/11/2026

### Estado Git
- Rama: feature/deduplicacion-tandas
- Punto de partida: 53dbcfc
- Persistencia atomica: 3a3ec56
- Retencion automatica: 917211e
- Limpieza y configuracion: f7a0cc7
- Sin push realizado durante este cierre.

### Funcionalidad implementada
- Guardado atomico de resultados y trades por tanda.
- Rollback completo ante errores de persistencia.
- Reserva de id_estrategia por usuario mediante bloqueo transaccional PostgreSQL.
- Retencion automatica posterior al guardado confirmado.
- Limite configurable de 1 a 10 tandas.
- Consentimiento explicito para autorizar eliminaciones.
- Borrado de tandas completas, incluyendo operaciones asociadas.
- Limpieza administrativa por fecha de tanda, utilizando MAX(fecha_ejecucion).
- Aislamiento de resultados entre usuarios.
- Extraccion segura de parametros de System.

### Validacion
- Prueba especifica de limpieza administrativa: 1 passed.
- Pruebas web seleccionadas: 18 passed.
- Suite completa: 327 passed (29.29 s).
- Suite ejecutada antes de confirmar los tres commits, sin cambios de codigo posteriores.

### Limitaciones conocidas
- MAX(id_estrategia) + 1 puede reutilizar identificadores eliminados.
- No todos los borrados manuales y administrativos usan el bloqueo de reserva.
- La fecha de tanda se representa mediante MAX(fecha_ejecucion) de sus resultados.
- No se ha realizado una nueva auditoria de datos reales en PostgreSQL.

### Seguridad y continuidad
- Preservar los dos stashes existentes.
- No incluir Data_Files, parches temporales ni modificaciones ajenas.
- Mantener fuera de estos commits los cambios pendientes del scheduler y start_web.bat.
- No considerar cerrada la rama hasta revisar documentacion y requisitos finales.

### Siguiente paso
1. Revisar y confirmar la documentacion de cierre.
2. Actualizar ARCHITECTURE.md con los contratos vigentes.
3. Verificar los archivos exactos antes de cada commit documental.
4. Abrir una conversacion independiente para el analisis funcional EMA.

---

## Continuidad EMA - analisis funcional y preparacion - 23/11/2026

### Entornos y punto de control verificado
- TradingCoreOld: servidor de pruebas en HP250; solo el responsable realiza pruebas y cambios.
- TradingCorePro: servidor de produccion en DESKTOP-1A1F26I; ambos equipos usan el mismo repositorio remoto GitHub, pero mantienen copias locales independientes. No desplegar cambios sin validacion y autorizacion.
- Ruta local comunicada en HP250: `C:\Users\juant\Proyectos\Python\TradingCore`.
- Rama activa verificada: `feature/deduplicacion-tandas`; HEAD: `3b90ef6` (`docs: documentar cierre de deduplicacion y retencion de tandas`).
- `git status`: seis archivos rastreados modificados ajenos a EMA: `routes/backtest_status.py`, `templates/_sidebar.html`, `templates/_tab_historial.html`, `templates/_tab_scheduler.html`, `templates/index.html` y `start_web.bat` (rutas bajo `scenarios/BacktestWeb/` donde corresponda); sin cambios preparados. Sin seguimiento: `Data_Files/`, `docs/Informe_auditoria_TradingCore.md`, `docs/PROJECT_HANDOFF_backup_2026-11-22.md`.
- Stashes preservados: `stash@{0}` (`WIP cambios locales inesperados tras handoff`) y `stash@{1}` (`WIP cambios inesperados rutas scheduler`).
- Pruebas antes de cambios EMA: `python -m pytest -q` -> **327 passed in 45.91s**, segun salida PowerShell del usuario.
- `git status --short` sobre los cinco archivos EMA principales no mostro cambios locales.
- La rama temporal `feature/ampliacion-filtros-ema` y el worktree adicional `TradingCore_EMA`, creados durante la preparacion, se retiraron sin errores; se continua en el repositorio habitual del HP250. No se hizo commit ni push para EMA.

### Objetivo EMA acordado
- Ofrecer al usuario la maxima libertad para combinar parametros EMA y evaluar estrategias distintas con backtesting de activos reales, sin imponer recetas de trading ni un editor ilimitado de reglas.
- Una configuracion de COMPRA EMA y una de VENTA EMA, independientes, evaluadas mediante **AND entre todas las condiciones activadas** de cada bloque. Las desactivadas no intervienen; si no se activa ninguna, ese bloque EMA no genera senal.
- Los cruces son **eventos puntuales**: solo se consideran verdaderos en la vela en que ocurren y el resto de condiciones activas han de cumplirse en esa misma vela; no quedan senales pendientes para velas posteriores.
- Mantener la integracion de la senal EMA de compra en el OR general con otros indicadores y conservar la separacion de filtros globales de compra (AND) y cierres tecnicos.
- Permitir combinaciones tecnicamente evaluables aunque sean contradictorias o no produzcan operaciones. Validar errores tecnicos de entrada, sin corregir ni bloquear decisiones de estrategia del usuario; advertencias informativas son admisibles.

### Matriz de parametros propuesta para compra y venta
- Periodos EMA rapida y lenta compartidos; evaluar por separado compra y venta.
- Condiciones de cruce alcista/bajista; posicion relativa rapida encima/debajo; pendiente ascendente/descendente de cada EMA; minimos y maximos locales de cada EMA.
- Separacion porcentual minima y maxima; distinguir separacion con signo y distancia absoluta.
- Evolucion de separacion: acercamiento y alejamiento; numero de velas de confirmacion; cambio minimo porcentual; ventanas temporales.
- Evaluacion temporal configurable: comparacion con N velas atras o persistencia N velas consecutivas; cambio minimo por vela o acumulado. Precisar semantica exacta al implementar y cubrirla con tests.
- No confundir el periodo de calculo EMA con la ventana de pendiente ni las velas de confirmacion.

### Interfaz y ayuda aprobadas como direccion de diseno
- Configuracion **progresiva**: mostrar parametros especificos al activar cada condicion; conservar valores ocultos al desactivar; controles compactos para escritorio y una columna en movil.
- Ayuda contextual accesible por raton y toque para cada control, con definicion, ejemplo, consecuencia operativa y limitacion. Revisar integralmente la ayuda modal EMA.
- Resumen visible de las condiciones activadas; preservar controles existentes y trazabilidad de motivos de entrada/salida para interpretar graficos y resultados.
- La adaptacion del menu principal lateral es una funcionalidad distinta y queda fuera de esta linea de trabajo.

### Revision de codigo y riesgos detectados en instantanea aportada
- Fuentes examinadas: `TradingCore_fuentes.zip` y documentacion compartida; la instantanea no sustituye al repositorio local vigente.
- `estrategia_system.py`: la serie EMA rapida depende de `ema_cruce_signal`; revisarla para que las condiciones independientes dispongan de datos.
- `Filtro_EMA.py`: posible retorno temprano que omite filtros porcentuales configurados; separar senales de filtros globales.
- `Logica_Trading.py`: revisar interaccion del fallback Buy & Hold con filtros aplicados y preservar el OR entre indicadores.
- La configuracion historica EMA utiliza OR entre ciertas senales internas y algunos controles cumplen simultaneamente papel de senal y filtro. **Pendiente definir compatibilidad/migracion de configuraciones guardadas**; no alterar silenciosamente resultados anteriores.

### Estado y siguientes pasos
- **Completado:** analisis funcional inicial, matriz propuesta, decisiones de combinacion AND interna y comportamiento puntual de cruces, revision de interfaz y comprobaciones Git/pruebas de partida.
- **Pendiente:** validar la matriz contra los archivos locales completos actuales y cerrar detalles de semantica temporal, compatibilidad historica, esquema de configuracion, tests y trazabilidad antes de editar codigo.
- Proxima accion recomendada: revisar esta actualizacion documental frente a `docs/PROJECT_HANDOFF.md` del HP250, sin sobrescribir cambios inesperados. Tras aprobacion, incorporar el apartado al handoff y comprobar su diff. No modificar codigo ni desplegar hasta revisar requisitos y pruebas.

---

## EMA v2 - implementacion y validacion funcional - 23/11/2026

### Implementacion realizada en TradingCoreOld
- EMA v2 instalada en HP250 mediante TradingCore_EMA_v2_iteracion_completa.zip.
- Motor con bloques independientes de COMPRA y VENTA, evaluados mediante AND.
- Incorporadas condiciones de cruces, pendientes, extremos locales, separaciones porcentuales y evolucion de distancia.
- Parametros temporales de comparacion, confirmacion y cambio minimo.
- Interfaz con seleccion de modo Clasico / EMA v2, ayudas y resumen de condiciones activas.
- Persistencia e integracion de parametros EMA v2 con el motor.
- Trazabilidad de los motivos EMA v2 en el historial de operaciones.
- El modo clasico se mantiene separado por version; falta validar su equivalencia mediante backtests reales.

### Pruebas automatizadas
- En HP250: python -m pytest -q
- Resultado comunicado: 353 passed.
- Referencia anterior: 327 passed.
- No se han comunicado fallos en la bateria completa.

### Backtests funcionales EMA v2
- Fecha: 23/11/2026.
- Intervalo: 1d. Cinco activos: SAN.MC, SAN, ACS.MC, ACX.MC y ANA.MC.
- EMA rapida: 25. EMA lenta: 175.
- Venta en las tres pruebas: fast_descending.
- Prueba 1: compra fast_ascending.
  Resultado medio: +94.48 %. Operaciones registradas: 403.
- Prueba 2: compra fast_ascending AND slow_ascending.
  Resultado medio: +98.94 %. Operaciones registradas: 334.
- Prueba 3: compra cross_up AND fast_ascending.
  Resultado medio: -1.88 %. Operaciones registradas: 23.
- Las tres pruebas finalizaron y mostraron resultados en el historial SQL.
- El historial registra explicitamente los nombres de las condiciones EMA v2.
- Los graficos muestran las operaciones y las series EMA rapida y lenta.
- La reduccion de operaciones en la tercera prueba es coherente con un cruce puntual, pero no sustituye a una comprobacion vela por vela.
- Las rentabilidades son resultados historicos del backtest, no una validacion de rentabilidad futura.

### Aspectos pendientes
1. Verificar cruces puntuales frente a las EMA de la vela anterior y actual.
2. Comprobar AND y umbrales temporales con casos de borde y backtests adicionales.
3. Comparar resultados del modo clasico con ejecuciones previas para confirmar compatibilidad.
4. Mejorar la visibilidad progresiva de parametros temporales no aplicables.
5. Revisar el resumen del grafico que muestra "Indicadores activos: Ninguno" pese a representar las EMA.
6. Completar la validacion funcional antes de considerar cerrada EMA v2.
7. Actualizar ARCHITECTURE.md con los contratos EMA v2 una vez estabilizados.

### Seguridad y continuidad
- Cambios implementados exclusivamente en TradingCoreOld (HP250).
- TradingCorePro no modificado ni desplegado.
- Sin commit ni push autorizados para EMA v2.
- Preservar los cambios locales ajenos a EMA y los stashes existentes.
- Proximo paso recomendado: comprobar compatibilidad real del modo clasico y los casos de borde de EMA v2.
---

## EMA v3 - señales OR, filtros AND e interfaz compacta

### Implementacion
- EMA v3 instalada en TradingCoreOld (HP250).
- Cada condicion EMA dispone de ON/OFF y funcion Señal (OR) o Filtro (AND).
- Compra y venta se configuran independientemente.
- Una operacion EMA requiere al menos una señal verdadera y todos los filtros EMA activos verdaderos en la misma vela.
- Las condiciones desactivadas no intervienen.
- Se mantienen separados los modos clasico, EMA v2 y EMA v3 para preservar las configuraciones historicas.
- La interfaz se ha compactado: seis condiciones principales por bloque, doce avanzadas plegables y parametros temporales plegables.
- Corregido el resumen dinamico de señales y filtros; funcionamiento comprobado visualmente.

### Pruebas y validacion
- Ultima bateria completa comunicada: python -m pytest -q -> 365 passed.
- Backtest EMA v3 realizado el 23/11/2026 a las 23:20.
- Cinco activos, intervalo 1d: SAN.MC, SAN, ACS.MC, ACX.MC y ANA.MC.
- Compra: cross_up OR slow_minimum, con fast_ascending como filtro AND.
- Venta: fast_descending como señal.
- Rendimiento medio registrado: +7.12 %.
- Operaciones registradas: 60.
- El historial identifica señales y filtros que participan en las operaciones.
- En ACX.MC se verifico una compra con cross_up y slow_minimum simultaneos y otra con solo slow_minimum.
- Se observaron avisos de reutilizacion de datos de cache de Yahoo; diferenciarlos de fallos del motor EMA.
- La interfaz compacta fue validada visualmente tras instalarse, manteniendo 365 pruebas superadas.

### Decisiones y trabajo pendiente
- Mantener disponibles las condiciones EMA avanzadas sin eliminarlas del motor.
- Revisar posteriormente que condiciones conviene mostrar como principales o recomendar como filtros.
- Incorporar compra inicial opcional, una sola vez por activo, respetando los filtros globales de compra.
- Mantener el comportamiento B&H heredado exclusivamente para compatibilidad clasica.
- No considerar concluidas las pruebas de compatibilidad clasica ni la validacion exhaustiva de cruces y umbrales temporales.
- Revisar el resumen de indicadores del grafico, que puede mostrar "Ninguno" aunque represente EMA.
- Actualizar docs/ARCHITECTURE.md cuando se estabilicen los contratos finales.
- No se han realizado commits ni push de EMA v3 ni despliegue a TradingCorePro.

---

## Posicion inicial de diagnostico - validacion 24/11/2026

- Incorporado control en Gestion de activos, desactivado por defecto.
- Posicion inicial incondicional por activo, sin exigir señales ni filtros de compra.
- Tras el cierre, las entradas posteriores utilizan la estrategia normal.
- Operacion identificada como POSICION_INICIAL en el historial SQL.
- Parche aplicado mediante instalador compatible con los cambios locales.
- Bateria completa: 370 passed.
- Backtest real con cinco activos: SAN.MC, SAN, ACS.MC, ACX.MC y ANA.MC.
- Verificada visualmente la entrada POSICION_INICIAL en los cinco activos.
- Comprobadas salidas tecnicas EMA y salidas por Stop Loss.
- Comprobadas compras tecnicas EMA v3 posteriores a la posicion inicial.
- Pendiente verificar exhaustivamente que no se repite la entrada forzada por activo.
- Pendiente revisar etiquetas StopLoss (BreakEven) asociadas a perdidas significativas.
- Pendiente validar de forma especifica la ejecucion temporal y el respeto al modelo de precios.
- Sin commits ni push. TradingCorePro no modificado.

---

## Auditoria de causalidad EMA v3 - 24/11/2026

- Incorporado tests/unit/test_ema_v3_causality.py.
- Ejecutadas 23 pruebas especificas de causalidad en HP250: 23 passed.
- Bateria completa posterior: 393 passed en 33.24 segundos.
- Comprobados los cruces puntuales y la confirmacion de extremos locales.
- Comprobada la independencia de las señales anteriores frente a datos futuros en los casos incluidos.
- Comprobada la combinacion OR de señales y AND de filtros EMA v3.
- Incluidos casos limite temporales y de compatibilidad EMA v2/v3.
- No se ha modificado el motor durante esta fase.
- Pendiente verificar el momento y precio de ejecucion de las ordenes.
- Pendiente ampliar la validacion de casos extremos cuando corresponda.
- Sin commits ni push. TradingCorePro no modificado.

---

## Cierre documental EMA v3 y posicion inicial - 24/11/2026

### Entorno y estado comprobado
- Desarrollo y pruebas en TradingCoreOld (HP250), ruta `C:\Users\juant\Proyectos\Python\TradingCore`.
- Ultima rama activa **observada** en esta conversacion: `feature/deduplicacion-tandas`. Referencia de commit **historica, no reconfirmada al cierre**: `3b90ef6`.
- Ultima suite completa comunicada por el usuario: `python -m pytest -q` -> **393 passed in 33.24s** (24/11/2026).
- El comando `git diff --check -- docs/PROJECT_HANDOFF.md` termino sin errores; solo aviso informativo de conversion LF/CRLF.
- Ningun commit ni push autorizado para EMA v2/v3 o posicion inicial en esta conversacion. TradingCorePro no modificado.

### Funcionalidades completadas y alcance de validacion
- EMA v3: condiciones ON/OFF con papel senal OR o filtro AND por bloque, compra y venta independientes; interfaz compacta y resumen dinamico comprobados.
- Posicion inicial de diagnostico: control en Gestion de activos, desactivado por defecto; una entrada incondicional por activo seguida de gestion y entradas normales. Comprobada visualmente en SAN.MC, SAN, ACS.MC, ACX.MC y ANA.MC.
- Auditoria de causalidad EMA: `tests/unit/test_ema_v3_causality.py`, 23 pruebas nuevas superadas en HP250; 393 superadas en total. No se modifico el motor durante esta auditoria.
- Se ha preparado una actualizacion de `docs/ARCHITECTURE.md` para reflejar los contratos y sus limites. Verificar que esta instalada antes de iniciar la nueva conversacion.

### Pendientes y riesgos que deben permanecer visibles
- **Siguiente linea de trabajo, en una conversacion nueva**: auditoria del motor de backtesting, momento de generacion de senales frente a vela y precio efectivo de ejecucion; investigar potencial `look-ahead bias` sin presuponer defecto.
- EMA: comparar configuraciones clasica, v2 y v3; ampliar pruebas de umbrales temporales y compatibilidad historica.
- Posicion inicial: comprobar exhaustivamente que no se repite por activo y reconciliar marca de decision, precio de la orden y precio efectivo real.
- BreakEven: proteccion de perdidas inicial mas exigente que el Stop Loss ordinario, segun aclaracion del usuario; su etiqueta con perdida no demuestra fallo.
- No incluir en futuros commits archivos `Data_Files`, ZIP, pruebas temporales ni cambios ajenos a la funcionalidad. Preservar stashes y modificaciones locales preexistentes.

### Protocolo de inicio de la conversacion nueva
- Leer `docs/PROJECT_HANDOFF.md` y `docs/ARCHITECTURE.md` **actuales del HP250**. Los archivos del proyecto ChatGPT son copias y no se sincronizan automaticamente.
- Verificar en orden y con un solo comando PowerShell por turno: `git status`, `git log --oneline -5`, `git stash list` y `python -m pytest -q` cuando corresponda. No asumir rama, HEAD ni stashes basandose en este cierre.
- No modificar codigo ni hacer commit/push sin verificar el estado real y recibir autorizacion.

## Cierre Git - 02/12/2026

- Rama: feature/deduplicacion-tandas.
- Commit EMA: b3ece43.
- Commit posicion inicial de diagnostico: ab7b171.
- Documentacion instalada y revisada.
- git diff --check: sin errores, solo avisos LF/CRLF.
- Suite de referencia: 425 pruebas superadas.
- Commit documental `525e6c3` confirmado el 02/12/2026; suite final comunicada: 425 passed in 10.37s.
- Scheduler y otros cambios independientes quedan fuera de estos commits.
- Sin push ni despliegue en TradingCorePro.

---

## DESPLIEGUE-01 - Cierre del despliegue en TradingCorePro - 08/12/2026

### Estado de los entornos
- ENVY: rama feature/deduplicacion-tandas, commit e6c0faf.
- GitHub: origin/main actualizado de 9bca38b a e6c0faf.
- TradingCorePro: rama main actualizada de ff6258c a e6c0faf.
- Los tres entornos quedan sincronizados en la misma version funcional.
- Push autorizado expresamente por el usuario.
- Actualizacion mediante fast-forward de nueve commits en produccion.
- 36 archivos modificados, 2989 inserciones y 349 eliminaciones.
- Sin conflictos ni reinstalacion de dependencias.
- Sin migraciones del esquema PostgreSQL.

### Infraestructura de produccion
- Repositorio: C:\TradingCore\app.
- PostgreSQL: 127.0.0.1:5433, base de datos trading_db.
- BacktestWeb: puerto 5000, acceso mediante Tailscale.
- Arranque mediante tarea programada TradingCore_BacktestWeb.
- TradingCore_BacktestScheduler permanece deshabilitada.
- Conservados los lanzadores locales start_web_unattended.ps1
  y start_scheduler_unattended.ps1.
- Conservados el entorno virtual y las credenciales de produccion.
- GitHub Actions revisado: publicacion de documentacion, sin
  despliegue de la aplicacion.

### Seguridad y recuperacion
- Interrupcion temporal del acceso autorizada por el usuario.
- BacktestWeb detenido antes del respaldo y actualizacion.
- PostgreSQL permanecio operativo.
- Referencia Git de recuperacion: deploy/envy-ff6258c.
- Commit anterior de produccion: ff6258c.
- Respaldo SQL previo al despliegue:
  C:\TradingCore\backups\trading_db_pre_e6c0faf_20261208_234117.dump
- Tamano del respaldo: 100922055 bytes.
- pg_dump finalizado correctamente.
- Verificacion completa de lectura mediante pg_restore:
  codigo de salida 0.
- No se ha realizado una restauracion de prueba.
- No restaurar la copia sobre produccion sin revisar los datos
  generados posteriormente y obtener autorizacion expresa.

### Pruebas y validacion funcional
- Suite completa de referencia en ENVY: 600 passed, 14 warnings.
- Compatibilidad de campos SQL y valores NULL comprobada
  directamente en PostgreSQL de produccion.
- Git de produccion sincronizado con origin/main, sin cambios
  pendientes en archivos versionados.
- BacktestWeb reiniciado mediante su tarea programada.
- Respuesta HTTP: 200 OK.
- Nuevo backtest ejecutado en TradingCorePro tras el despliegue:
  TEF.MC, intervalo 1d, estrategia EMA, tanda 38, resultado 88653.
- EMA lenta 200 y EMA rapida 35.
- Regeneracion grafica satisfactoria desde el historial SQL.
- La aplicacion informa de concordancia de metricas, diario
  de ejecucion y estado final.
- Verificados visualmente equity, EMA, compras, ventas y
  Stop Loss escalonado.
- MOTOR-01 e INC-GRAF-01 operativos en produccion para el caso
  funcional comprobado.
- El usuario confirma que el resultado corresponde a un
  backtest nuevo posterior al despliegue.

### Limitaciones e incidencias pendientes
- stop_web.bat presenta un error de ruta al intentar detener
  PostgreSQL en TradingCorePro. Registrar como incidencia
  independiente; corregir en ENVY antes de desplegar.
- Utilizar las tareas programadas de produccion para gestionar
  BacktestWeb. Evitar el lanzador generico de parada.
- Scheduler deshabilitado y no validado en produccion.
- No se ha realizado una auditoria exhaustiva de todos los
  resultados historicos, usuarios o politicas de retencion.
- No se ha ejecutado la suite completa en produccion.
- Preservar los stashes existentes en ENVY.

### Conclusion y siguiente paso
- DESPLIEGUE-01: actualizacion tecnica y validacion funcional
  satisfactorias.
- TradingCorePro operativo con el commit e6c0faf.
- No se requiere revertir el despliegue.
- Retomar FUND-01A.5 en su conversacion correspondiente.
- Mantener separados los desarrollos funcionales y los
  despliegues de produccion.
- GitHub queda establecido como repositorio central para
  futuras actualizaciones controladas de TradingCorePro.
