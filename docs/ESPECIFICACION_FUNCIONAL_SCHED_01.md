# TradingCore — Especificación funcional del Scheduler básico (SCHED-01)

**Fecha de revisión:** 24/12/2026
**Estado:** alcance simplificado acordado con el responsable; no autoriza activaciones, envíos reales ni despliegues.
**Referencia funcional:** `TradingCore_7c32b65.zip`, rama `feature/sched-02-a`; SCHED-02.A.1 consolidado en `57fa857`. ENVY: 700 passed, 20 warnings. TradingCorePro: `756ac58`, Scheduler deshabilitado. Véanse PROJECT_HANDOFF.md, ARCHITECTURE.md y ROADMAP.md.

Esta revisión sustituye el alcance de la primera puesta en funcionamiento de la especificación inicial del 24/12/2026. La versión anterior se conserva en Git. Se mantienen los identificadores históricos para trazabilidad, no la obligación de completar todas sus propuestas antes de activar el Scheduler.

## 1. Objetivo y alcance mínimo

Utilizar TradingCore regularmente para consultar el estado simulado de los activos, detectar oportunidades y vigilar stops. No se envían órdenes ni se confirma operativa real. Reutilizar APScheduler, configuración por usuario, motor común, descarga/caché OHLCV, filtros, PostgreSQL, HIST-01, informe existente y monitorización de BacktestWeb. Se prioriza un piloto diario de alcance limitado y después el uso habitual; no rediseñar los componentes que ya funcionan.

- `scheduler_activo` y `enviar_mail` son preferencias independientes por usuario. El Scheduler está desactivado por defecto. SCHED-02.A.1 ya está validado en ENVY. El correo manual conserva el consentimiento Enviar Mail y el destinatario configurado, independientes de scheduler_activo; comparte el formato HTML desde la ampliación SCHED-03.D.
- Backtests manuales y automáticos comparten motor, historial SQL, numeración y **una sola política de conservación por usuario**. No registrar origen ni crear campos, tablas, estados SQL o retenciones separadas por este motivo.
- La política común puede eliminar las tandas más antiguas, sean manuales o automáticas, solo cuando exista el consentimiento de borrado ya requerido. Para el piloto, elegir un usuario sin autorización de retención automática o desactivarla con permiso; no borrar historial para realizar la prueba.
- Mantener la fecha de inicio, estrategia, activos, capital, parámetros, filtros, modelo de ejecución y reglas de posiciones abiertas; no forzar liquidaciones al final. No modificar las garantías temporales de los fundamentales ni adelantar FUND-02/FUND-07.
- Mantener los permisos existentes: cada usuario configura sus datos; el administrador monitoriza. El proceso se administra desde Windows; no añadir botones de control web.

## 2. Requisitos imprescindibles antes del piloto real

### R1. Programa y fechas

- Primera prueba en temporalidad diaria (1d), un usuario y un conjunto reducido de activos de mercados con cierre conocido. Horario objetivo diario: lunes a viernes a las 20:00, Europe/Madrid (ajuste aprobado el 28/12/2026, antes 23:00; validado en ENVY con ejecución real puntual del 28/12/2026 y desplegado en TradingCorePro en 31d508b; piloto original a las 23:00 validado con correo recibido; disparos continuos a las 20:00 del 29 y 30/12/2026 acreditados mediante tandas 66 y 67, cuatro velas objetivo e instantáneas válidas por sesión, correo del 29 recibido y estado ok/SMTP aceptado del 30; retención consentida de cinco, tres tandas conservadas tras borrado manual confirmado). Semanal: viernes a las 23:00; mensual: tras la última sesión del mes. Validar semanal/mensual antes de habilitar usuarios de esas temporalidades; revisión intradiaria aplazada.
- La fecha final automática no queda limitada al fin de un backtest manual ni a ayer cuando la sesión relevante ya ha cerrado. La ejecución inmediata fuera de hora no debe incluir velas en formación. No modificar los rangos de los backtests manuales. La configuración individual del horario y su corte por usuario, coordinados con los mercados y disponibilidad real de datos, queda como evolución futura; no se implementa en este ajuste.
- Confirmar la última vela efectivamente cerrada por activo. El reloj por sí solo no demuestra cierre ni disponibilidad; ante incertidumbre, utilizar una referencia conservadora y no presentar una señal como actual. En festivos o sin nueva vela, no tratar datos anteriores como una novedad.
- Reutilizar los mecanismos de descarga y respaldo. Una caché modificada hoy puede contener datos antiguos o una vela parcial del mismo día. Cuando corresponda al cierre, actualizar si es necesario, permitir sustituir una vela del mismo día por su versión completa validada y proteger el histórico frente a descargas degradadas. No forzar descargas repetidas por usuario cuando se dispone de una vela cerrada válida.
- Registrar última fecha realmente disponible y las incidencias de los activos sin datos/obsoletos. Continuar con otros activos si es posible; no anunciar novedades no acreditadas. Limitar el alcance al caso diario piloto, sin construir ahora un calendario universal ni rediseñar DATOS-01.

### R2. Ejecución segura y resultado

- Reutilizar ejecución secuencial de APScheduler, jobs por usuario, protección de instancias y transacción SQL existente. Verificar que no se puede arrancar simultáneamente otra instancia del Scheduler (incluido `--ahora`); preferir una protección mínima común a las vías de arranque. No ejecutar manualmente backtests ni otras actualizaciones que escriban cachés durante el piloto; no afirmar seguridad de concurrencia general sin validarla.
- Conservar transacción SQL por tanda y bloqueo de numeración por usuario. No hace falta deduplicar resultados por identidad temporal ni distinguir origen; no reejecutar automáticamente un backtest por un fallo de correo.
- Utilizar logs y estado JSON/PID actuales. Una ejecución sin resultados no es un éxito con tanda guardada; un fallo SQL tampoco. Mostrar/registrar las incidencias y el resultado parcial cuando corresponda, sin nueva arquitectura de persistencia.
- Revisar que el inicio/parada y la comprobación de proceso no afecten a otro proceso. Evitar lanzar el modo inmediato desde la web mientras el proceso continuo esté activo.

## 3. Informe y correo: reutilización

- Informe manual y automático SCHED-03.D (alcance ampliado y aprobado 30/12/2026, desplegado en TradingCorePro en 5a844c7): las diez columnas predeterminadas de Seguimiento de activos, sin gráfico ni acciones web, en su mismo orden y formato numérico/visual; filas por símbolo. HTML y alternativa de texto con los mismos datos SQL de la tanda recién confirmada, aislada por usuario e IDs. Mantener el asunto, advertencia de simulación, señales pendientes, unidades, stops por posición, N/D e incidencias de datos; no confundir último cambio operativo con una actualización del stop o señal pendiente. Sin recalcular indicadores ni comparar novedades entre tandas. Un único generador para ambas ejecuciones; enviar exclusivamente con Enviar Mail activo y destinatario no vacío. La ampliación elimina el formato antiguo y el argumento scheduled_report, no cambia el corte diario ni el transporte. Recepción real del HTML manual de europa y coincidencia con Seguimiento confirmadas por el responsable el 30/12/2026; pendiente primera recepción real del HTML automático de juan con el nuevo código, cron previsto 31/12/2026 a las 20:00.
- Piloto inicial sin correo; después, preparar/configurar SMTP del entorno correspondiente y comprobar destinatario autorizado. En TradingCorePro se configuró y verificó SMTP durante SCHED-03.A; el piloto original de SCHED-03.C confirmó recepción. No se modifican esas credenciales en SCHED-03.D. No compartir credenciales ni realizar envíos de prueba sin permiso.
- Antes de habilitar correo real, corregir la notificación de éxito falso: registrar aceptación SMTP solo cuando el transporte confirme éxito, distinguir error o incertidumbre y conservar la tanda ya guardada. Usar espera acotada; sin reintentos automáticos complejos ni reenvíos ciegos. Probar con transporte simulado y luego un destinatario autorizado.
- El alcance HTML de SCHED-03.D se limita a estas diez columnas. Posponer comparación de señales entre ejecuciones, informes archivados, recuperación automática de ejecuciones perdidas y reintentos avanzados. Acordar mejoras posteriores según experiencia de uso.

## 4. Diagnóstico de solo lectura y orden reducido

Hallazgos comprobados en el ZIP `7c32b65` (no se han modificado módulos funcionales):

| Área | Código existente / situación | Acción mínima |
|---|---|---|
| Activación | `scheduler_preferences.py` y Scheduler/Web; pruebas y persistencia validadas. | Reutilizar. |
| Horarios y fin | `backtest_scheduler.py`: 1d a las 22:00, 1wk lunes 09:00, 1mo día 1 a las 09:00; no pasa fin dinámico. `Backtest.py` usa fin guardado o ayer. `routes/helpers.py` replica etiquetas. | Ajustar diario y fecha final automática; coherencia de etiquetas; otras temporalidades antes de habilitarlas. |
| Datos | `Data_download.py`: frescura por mtime del día; protege caché degradada y registra `range_end`, pero no comprueba que la última vela sea cerrada y rechaza descargas de igual cobertura aunque cambie la última vela. | Revisión localizada de frescura/cierre y diagnóstico por activo para 1d; conservar protecciones. |
| SQL y retención | `DBStore.save_backtest_batch`: transacción, rollback, numeración segura con bloqueo PostgreSQL por usuario. `historial_retention.py`: consentimiento explícito y límite común 1–10. | Reutilizar sin migración; preservar consentimiento, comprobar historial en piloto. |
| Concurrencia | APScheduler usa un trabajador, coalesce, max_instances=1 y replace_existing por job; no impide dos procesos. PID informativo sin exclusión atómica; `--ahora` no usa PID. Ruta admin permite lanzarlo aun con proceso continuo. Tarea Windows IgnoreNew y lanzador de producción con protección según diagnóstico anterior. | Proteger arranque común y evitar ejecución simultánea; no crear identidad durable de cada ejecución. |
| Resultado | `Backtest.py` devuelve DataFrame vacío cuando el motor no devuelve resultados; Scheduler solo comprueba None y puede marcar ok sin tanda. SQL fallido devuelve None. | Corregir resultado vacío y reflejar incidencias en estado/log existentes. |
| Correo | `utils_mail.py` retorna sin error propagado cuando faltan credenciales o falla SMTP; `Backtest.py` registra enviado tras llamar. | Corregir antes de habilitar mail real, no antes del piloto sin correo. |

Orden propuesto, que sustituye el anterior como condición de puesta en funcionamiento:

1. SCHED-01.1 y SCHED-02.A.1: completados.
2. SCHED-02.A.3 / SCHED-02.B / parte mínima de SCHED-03.B: R1 y R2, cambios localizados y pruebas con datos/tiempo simulados. SCHED-02.A.2 (origen de tandas/nuevos estados SQL) y SCHED-02.A.4 (retención separada) retirados del alcance; no implementar.
3. SCHED-03.C, piloto ENVY: una ejecución real autorizada sin correo, comprobación de datos, SQL, historial, logs, monitorización y parada; después prueba programada diaria si el resultado es correcto y se autoriza. Revisar la suite general tras los cambios; no repetir diagnósticos ya acreditados.
4. SCHED-03.A mínimo: preparar SMTP y corregir/validar el resultado del transporte antes de envíos reales. Si no se solicita correo, el piloto sin correo no depende de este bloque.
5. SCHED-03.C, TradingCorePro: despliegue autorizado, comprobación local de entorno, preferencia del usuario, retención y datos; empezar con un usuario y temporalidad ya validados. Validar SMTP si se habilita. Mantener posibilidad de detener tarea sin afectar BacktestWeb.
6. SCHED-02.C y mejoras de SCHED-03.A/B: aplazadas; incorporar solo según necesidad operativa.

## 5. Criterios de aceptación y límites

- [x] Activación y correo independientes, persistencia, aislamiento y protección de carga de configuraciones (SCHED-02.A.1).
- [ ] Pruebas focales de horario/fin, vela cerrada, caché del mismo día, descarga fallida/obsoleta, resultado vacío/SQL y exclusión de instancias; dependencias simuladas.
- [ ] Regresión general y revisión de diff; actualizar handoff tras cada avance.
- [ ] Autorización explícita de piloto ENVY: usuario único, temporalidad 1d, mercados acotados, sin correo, sin retención, sin ejecuciones manuales simultáneas. Acreditar fechas de velas y resultados SQL; comprobar estado y detener.
- [ ] Correo, solo si se habilita: transporte simulado correcto y fallido; configuración SMTP y destinatario revisados, envío real expresamente autorizado.
- [ ] Despliegue/activación TradingCorePro por separado y con autorización. No habilitar usuarios o temporalidades no validados.

No ejecutar pruebas reales ni modificar tareas Windows, preferencias, bases de datos, producción, credenciales o historial sin la autorización correspondiente. No realizar commits/push sin autorización. No se requiere crear tablas nuevas para este alcance. La primera utilización no queda condicionada a informes HTML, estados SQL avanzados, recuperación/reintentos automáticos ni distinción de tandas. Se conservan las mejoras históricas y decisiones anteriores en Git y en el handoff.
