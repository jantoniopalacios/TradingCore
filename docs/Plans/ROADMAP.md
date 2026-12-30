# Hoja de ruta de TradingCore

## HIST-02 - Información técnica y operativa en el historial SQL (ampliado el 27/12/2026)

Alcance funcional aprobado: dos vistas predefinidas y personalizables del mismo historial, sin duplicar resultados ni perder las prestaciones de HIST-01. Alcance acordado desplegado y validado en ENVY y TradingCorePro (31d508b), junto con horario 20:00. Alcance acordado cerrado definitivamente el 30/12/2026 tras verificar tandas automáticas 66 y 67; D en standby, E pendiente.

- Seguimiento de activos: símbolo, último cierre analizado, MOM y EMA-MOM con dirección respecto a la vela anterior, diferencia MOM menos EMA-MOM (pp), rentabilidad, último cambio, estado/unidades, SL vigente, distancia porcentual al SL y gráfico.
- Evaluación de estrategias: conservar rentabilidad, B&H, diferencia B&H, Sharpe, Max DD, Profit Factor, operaciones cerradas y Win Rate, además de los accesos existentes. Renombrar OPS. a Cerradas. Cero cierres y PF/Win Rate N/D son coherentes cuando solo hay posiciones abiertas; no se ha identificado una incidencia por ese motivo.
- Selector global, preferencia por usuario (Seguimiento como valor inicial propuesto), catálogo común de columnas, personalización por vista, visibilidad y orden de columnas, ordenación múltiple y filtros individuales combinables. Mantener símbolo identificable, resumen fijo, detalle y gráfico accesibles, contador visible/total y limpieza/restauración explícita. Los filtros no modifican tandas ni el significado del resumen completo; un resumen filtrado independiente será una decisión posterior. Mismas tandas para ejecuciones manuales y automáticas.
- Catálogo ampliable por categorías técnica, operativa y evaluación, con identificador estable, nombre, tipo, unidad, origen, formato y capacidades de ordenación/filtrado. Valores brutos separados de presentación y dirección; distinguir N/D de cero. Preferencias por usuario y vista para columnas y ordenación; filtros temporales de sesión. Separar preferencias de interfaz de configuración ejecutable, Scheduler y resultados SQL.
- Extensibilidad futura a fundamentales: EPS, LTM EPS y variación, PER, PER M5Y, margen de seguridad, Full Ratio y trazabilidad. No implementar ni poblar estos datos en HIST-02.3. Aplicar disponibilidad temporal y prevención de look-ahead, continuidad, vigencia y suficiencia de FUND-02; no usar datos actuales para rellenar históricos. Coordinar con FUND-01A y CARTERA-02; estudiar disponibilidad independientemente del filtro fundamental en un desarrollo posterior.
- Persistir valores de la última vela analizada, fecha, periodos y variaciones cuando estén disponibles. HIST-02.2 implementa `_history_indicators` reutilizando el cálculo del gráfico incluso con Momentum desactivado; cierre y estado final ya acreditados en _execution_state. No alterar señales, filtros, calentamiento ni reglas de trading. No recalcular históricos al consultarlos ni inventar valores ausentes; conservar N/D y distinguir cero de ausencia.

| Incremento | Alcance | Estado |
|---|---|---|
| HIST-02.1 | Revisar código real, disponibilidad, procedencia y persistencia de indicadores finales. | Concluido, diseño aprobado |
| HIST-02.2 | Incorporar MOM, EMA-MOM, periodos, fecha y variaciones a la nueva instantánea; reutilizar cierre existente. | Validado y consolidado en ENVY (32f7fb5) |
| HIST-02.3 | Vistas personalizables del historial, selector, ordenación y filtrado. | A-C consolidados; ampliación D/E aplazada |
| HIST-02.3.A | Modelo común de datos, catálogo extensible de columnas y dos vistas predefinidas. | Validado y consolidado en ENVY (6364628; 763 pruebas) |
| HIST-02.3.B | Selección, visibilidad y orden de columnas. | Validado y consolidado en ENVY (6e82aac; 765 pruebas) |
| HIST-02.3.C | Ordenación múltiple, prioridades y desactivación individual; recuperar orden por símbolo. | Validado y consolidado en ENVY (3c2c558; 767 pruebas) |
| HIST-02.3.D | Filtros individuales y combinados por columna según tipo y contador de activos visibles. | Standby, diseño funcional documentado; no implementado |
| HIST-02.3.E | Persistencia de preferencias por usuario y vista, restauración de valores iniciales y validación de interfaz. | Pendiente; no iniciar por ahora |
| HIST-02.4 | Validar coherencia con detalle, gráficos, ejecuciones manuales y Scheduler; contrastar indicadores en regeneración. | Validado en ENVY y TradingCorePro |
| HIST-02.4.1 | Diagnóstico de regeneración, contraste y calentamiento actual; diseño mínimo de comparación técnica. | Concluido, diseño aprobado |
| HIST-02.4.2 | Reutilizar instantánea técnica regenerada y comparar con SQL; ampliar aviso de origen/contraste. | Validado y consolidado en ENVY (62797da; 787 pruebas) |
| HIST-02.4.3 | Validación de integración real manual/Scheduler en ENVY. | Validado: tandas 4 y 5 de europa |
| HIST-02.4.4 | Validación funcional conjunta de historial, detalle y gráficos. | Validado: 6/6 gráficos y vistas/admin |
| HIST-02.5 | Pruebas, documentación, despliegue autorizado y validación del piloto. | Finalizado 30/12/2026: despliegue 31d508b, validación operativa tandas 66/67 |

Estado histórico (27/12/2026): HIST-02.1 consolidado en `85f5d4a`; HIST-02.2 validado y consolidado en `32f7fb5`, rama feature/hist-02 sincronizada con GitHub (754 passed, 25 warnings, 26 subtests). Tanda 3 de europa: seis activos con indicadores acreditados y Momentum desactivado; SAN.MC coincide con gráfico. Sin migración SQL ni despliegue. HIST-02.3 ampliado y aprobado en `ec9347f`; A validado y consolidado en `6364628` (763 passed, 25 warnings, 26 subtests). B validado y consolidado en `6e82aac` (765 passed, 25 warnings, 26 subtests). C validado y consolidado en `3c2c558` (767 passed, 25 warnings, 26 subtests; 6 pruebas JavaScript en ChatGPT): ordenación múltiple independiente por vista, prioridades, desactivación, N/D y nueve comprobaciones funcionales aprobadas. El responsable considera suficiente la funcionalidad A-C y aplaza D (standby); E permanece pendiente. HIST-02.4/5 pendientes de decisión y ejecución; no se ha desplegado HIST-02. No intervenir en TradingCorePro durante el piloto de juan. Ver PROJECT_HANDOFF.md y ARCHITECTURE.md. Mantener todos los IDs y pendientes previos.

### HIST-02.4 - Decisión de continuidad (28/12/2026)

HIST-02.4.1 concluido sin cambios funcionales sobre ZIP `6984d6c`, rama feature/hist-02 sincronizada; 767 pruebas de referencia. El gráfico se regenera y contrasta métricas, diario y estado final, pero no indicadores técnicos finales; el runner ya los calcula. Experimentos sintéticos confirman diferencias técnicas posibles con el mismo último cierre y que el precalentamiento altera la EMA; sin discrepancia real constatada. HIST-02.4.2 aprobado con alcance mínimo: transporte de instantánea técnica ya calculada, contraste de fecha, periodos, valores brutos y ausencia, aviso existente; no modificar motor, renderizador ni históricos SQL. Seguir .3 y .4 en ENVY; HIST-02.5 solo con autorización y tras verificar piloto. D standby, E pendiente. WARM-01 priorizado como desarrollo independiente posterior a HIST-02, no como parte de .2.

### HIST-02.4 - Validación del contraste técnico (28/12/2026)

HIST-02.4.2 validado en ENVY sobre base `1494fd7`: 787 passed, 25 warnings, 41 subtests; seis activos de tanda 3 de europa con 5/5 valores técnicos coincidentes cada uno; ACS.MC de tanda 2 sin instantánea SQL, no verificable 0/5. Comparación de fecha, periodos y cinco valores brutos, tolerancia absoluta 1e-8 y dirección de variaciones; aviso separado de métricas, diario y estado. Sin cambiar motor, renderizador ni resultados SQL. Consolidado en `62797da`; .3 y .4 validados posteriormente en ENVY; .5 pendiente de despliegue y validación del piloto.

Evolución futura de gráficos (documentada por decisión del responsable, sin implementación ni cambio de prioridad):

- Gráfico histórico recalculado (actual): estrategia y periodo originales, datos disponibles en el momento de visualizar; contraste con SQL, no certifica identidad de todas las series.
- Gráfico original (futuro): conservar una instantánea fiel y trazable de la ejecución original; estudiar conservación del gráfico o de datos/resultados y versión de cálculo necesarios para reproducirlo.
- Gráfico actualizado (futuro): extender explícitamente el periodo hasta la última cotización disponible y mostrar la evolución posterior, diferenciado del histórico. No sobrescribir resultados históricos SQL.
- Retomar solo cuando exista una necesidad funcional; no ampliar HIST-02 con estas modalidades ni alterar la prioridad independiente de WARM-01. D sigue en standby, E pendiente.

### HIST-02.5 - Cierre funcional ENVY (28/12/2026)

Integración `8e155b7` con horario diario 20:00 (`3e9d518`); regresión 790 passed, 25 warnings, 41 subtests. Tanda 4 manual: seis instantáneas acreditadas con Momentum activo idénticas a tanda 3 con Momentum desactivado. Tanda 5 Scheduler puntual: seis activos y velas del 28/12 acreditadas, estado ok, seis instantáneas válidas, historial 1–5 conservado, sin correo/retención. Validación conjunta de vistas, detalle, admin, 30/30 valores técnicos y contraste previo en gráficos de tanda 5, cero real de IBE.MC y N/D de tanda 2. Alcance acordado completo en ENVY y desplegado posteriormente en TradingCorePro (31d508b). Ver PROJECT_HANDOFF.md.

D standby y E pendiente, modalidades futuras de gráfico y fundamentales no implementados. WARM-01 permanece siguiente desarrollo funcional prioritario independiente tras cierre HIST-02 y validaciones operativas SCHED.

### HIST-02.5 - Despliegue verificado (28/12/2026)

ENVY, GitHub y TradingCorePro sincronizados en 31d508b (main); 790 passed/25 warnings/41 subtests en ENVY y 789 passed/1 skipped/25 warnings/41 subtests en servidor. Respaldo verificado, lanzadores locales/stashes conservados, sin migración SQL. BacktestWeb y Scheduler Running; tanda 65 de juan anterior al despliegue validada en ambas vistas, detalle y gráfico, técnicos N/D y 0/5 no verificable, métricas originales y posiciones conservadas. SCHED-03.C original validado: cron 23:00, cuatro activos con vela 28/12, retención de tandas 61–65 y correo recibido. Validación operativa posterior completada el 30/12/2026.

### HIST-02.5 - Cierre definitivo (30/12/2026)

Tandas automáticas 66 y 67 de juan (29 y 30/12): cuatro activos por día, fechas objetivo acreditadas, 8/8 instantáneas con 40/40 valores técnicos disponibles aun con Momentum desactivado, fechas/periodos y métricas válidos. Ambas vistas y 4/4 gráficos de tanda 67 aprobados por el responsable (20/20 valores contrastados, métricas/diario/estado coincidentes; cero cerradas, PF/Win Rate N/D). Retención autorizada límite 5, tandas 65–67 existentes tras borrado manual confirmado. Correo del 29 recibido, cron del 30 ok y SMTP aceptado. Alcance HIST-02 cerrado; no repetir backtests. D standby, E pendiente; WARM-01 prioritario independiente. Pendiente validación del nuevo HTML automático de SCHED-03.D en su propia línea.

### HIST-02.3.D - Diseño funcional en standby (27/12/2026)

No implementado. Retomar únicamente por decisión del responsable cuando necesite filtros estilo Excel.

| Subincremento | Diseño previsto |
|---|---|
| HIST-02.3.D.1 | Modelo común de filtros usando claves, tipos y capacidades del catálogo; funciones de comparación y pruebas sin interfaz. |
| HIST-02.3.D.2 | Interfaz por columna: selección de valores (símbolo, estado, fechas y números según catálogo), rangos numéricos y de fechas, selección de dirección de MOM/EMA-MOM y N/D. |
| HIST-02.3.D.3 | Integración de filtros combinados, contador visible/total por tanda, limpieza individual/global y validación de vistas, ordenación, columnas y accesos. |

- Reutilizar valores brutos, fechas y direcciones acreditadas, sin redondear para comparar ni confundir N/D con cero. Seleccionar varios valores de una columna; combinar criterios de columnas distintas mediante AND. Revisar la semántica exacta, límites inclusivos y tratamiento de filtros de columnas ocultas al diseñar D.1/D.2, evitando filtros invisibles inadvertidos.
- Filtros temporales de sesión, independientes de los resultados y de la configuración de estrategia; prever independencia por vista. Mostrar explícitamente filtros activos, permitir limpiar todos y conservar resumen económico de la tanda completa aunque se oculten activos. No borrar filas SQL ni recalcular resultados; un posible resumen filtrado separado queda fuera del compromiso inicial.
- Extensibilidad a categorías fundamentales futuras con valores acreditados y disponibles en la fecha del análisis (FUND-02); no añadir ni reconstruir fundamentales en este incremento. E permanece pendiente para preferencias persistentes de columnas y ordenación, no para persistir filtros inadvertidamente.
- Al retomar, consultar PROJECT_HANDOFF.md y ARCHITECTURE.md, comprobar rama/estado/commit/pruebas y obtener ZIP vigente. Recordar este diseño al responsable cuando solicite filtros o revise el roadmap, sin iniciar desarrollo automáticamente.

## SCHED - Alcance simplificado acordado (24/12/2026)

Especificación vigente: [ESPECIFICACION_FUNCIONAL_SCHED_01.md](../ESPECIFICACION_FUNCIONAL_SCHED_01.md). Prioridad: poner en funcionamiento el Scheduler existente con garantías mínimas y mejorar según uso real.

| Incremento | Alcance revisado | Estado |
|---|---|---|
| SCHED-01.1 | Diagnóstico y línea base | Completado |
| SCHED-02.A.1 | Activación independiente por usuario | Completado en ENVY (57fa857) |
| SCHED-02.A.2 | Origen de tandas y persistencia de estados SQL | Retirado del alcance; historial común y estado JSON existente |
| SCHED-02.A.3 | Exclusión mínima de procesos y resultado fiable | Pruebas y estado del piloto puntual validados en ENVY |
| SCHED-02.A.4 | Retención independiente | Retirado del alcance; retención común autorizada |
| SCHED-02.B | Fin automático, corte diario y frescura 1d | Validado con datos reales en piloto puntual ENVY |
| SCHED-02.C | Comparación de novedades y recuperación avanzada | Aplazado |
| SCHED-03.A | SMTP y resultado real del transporte | Desplegado; SMTP y recepción de prueba validados en TradingCorePro |
| SCHED-03.B | Ajustar horarios/etiquetas y protecciones de arranque | Tarea continua activa; próxima ejecución diaria verificada; otros intervalos pendientes |
| SCHED-03.C | Piloto ENVY, despliegue y piloto TradingCorePro | Validado: 28/12/2026 23:00, juan, tanda 65, 4 activos, retención y recepción del correo; código del piloto 25383e7 |
| SCHED-03.D | Informe HTML manual y automático: diez columnas de Seguimiento de activos | Desplegado en TradingCorePro (5a844c7); correo manual real validado; pendiente primera recepción del cron natural con HTML |

SCHED-02.A sigue en desarrollo con alcance reducido. No se diferencia origen de tandas manuales y automáticas, comparten numeración, historial y política de conservación con consentimiento existente. Sin nuevas tablas/columnas por este motivo. El piloto puntual 1d de ENVY se ha validado con un usuario, sin correo ni retención y sin backtests manuales simultáneos: corte y caché, ejecución, persistencia SQL y estado. Se corrigió además la pérdida de condiciones EMA v2/v3 en la carga automática. Correo HTML, reintentos/recuperación avanzados y ampliaciones de monitorización no bloquean la primera puesta en marcha. Mantener los identificadores históricos y el resto de líneas de desarrollo; fundamentales independientes aplazados hasta FUND-07. No activar ni desplegar ni enviar correo real sin autorización expresa.


### SCHED-03.D - Mejora del informe automático y ampliación manual (30/12/2026)

Correo del cron diario de juan del 29/12/2026 a las 20:00 recibido, según captura aportada por el responsable; cron del 30/12 20:00 completado en 5 s, 4 resultados/485 registros de diario y correo=sent con código anterior. Primera entrega HTML validada en ENVY (800 passed, 29 warnings, 41 subtests; seis activos de europa contrastados), consolidada en `87c4089`; ampliación manual con generador común consolidada y publicada en `5a844c7` (810 passed/39 warnings/41 subtests). Despliegue conjunto autorizado posterior al cron del 30, pruebas servidor 809 passed, 1 skipped, 39 warnings, 41 subtests, servicios Running y HTTP 200. Prueba manual real autorizada de europa: HTML recibido y valores coincidentes con Seguimiento, confirma el responsable. Pendiente primer disparo natural con HTML de juan 31/12 20:00 y comprobaciones operativas SQL/estado/vela/retención; no repetir una sesión procesada. Sin ampliar a novedades, archivo, preferencias personalizadas ni reintentos; WARM-01 conserva prioridad independiente.

### Ajuste de horario diario (28/12/2026)

Horario habitual aprobado de 20:00 Europe/Madrid L-V para 1d, sustituyendo conjuntamente disparo, corte y etiqueta de 23:00. Conserva validación de la vela y demás intervalos. Rama independiente fix/scheduler-horario-diario; validado en ENVY (743 pruebas), integrado en main (3e9d518) y feature/hist-02 (8e155b7). Validación real --ahora en ENVY a las 20:02, seis resultados/velas del 28/12 y estado ok. Desplegado en TradingCorePro (31d508b), cron real 20:00 acreditado el 29 y 30/12 con cuatro resultados por día y velas objetivo, instantáneas SQL válidas, correo del 29 recibido y estado ok/SMTP aceptado del 30. Piloto original de juan a las 23:00 validado.

Evolución futura: permitir configuración del horario por usuario, coordinada con mercados, zona horaria, calendario y disponibilidad acreditada de la vela. No implementada ni priorizada en este ajuste; no anticipar datos de mercados aún abiertos. HIST-02 desplegado y cerrado.

## Prioridades estratégicas acordadas (23/12/2026; actualizadas 30/12/2026)

Esta planificación prevalece sobre los órdenes y próximos pasos históricos. Se conservan todos los identificadores, alcances pendientes y evidencias anteriores.

1. SQL-01: consulta, restauración y eliminación individual confirmada de copias de seguridad; validar recuperación en clúster aislado, sin restaurar sobre producción ni clúster activo. SQL-02 conserva automatización y políticas de conservación.
2. WARM-01: calcular indicadores desde el inicio del histórico disponible hasta el corte correspondiente; limitar operaciones, capital inicial y métricas al periodo elegido. Advertir histórico insuficiente y evitar anticipación.
3. CARTERA-01: universos configurables.
4. CARTERA-02: ranking y radar de oportunidades.

Desarrollar secuencialmente SQL-01 y WARM-01, en conversaciones y ramas independientes, completando validación y despliegue autorizado antes de iniciar la siguiente. SCHED-03.D conserva su validación operativa pendiente, sin bloquear SQL-01. HIST-02 permanece cerrado; DATOS, MOTOR, FUND, SQL-02, restantes SCHED y CARTERA conservan sus pendientes.

MANT y RET permanecen como líneas transversales. Las prioridades son estratégicas, no fases secuenciales obligatorias: se permiten incrementos parciales e intercalados según utilidad, dependencias y riesgos. Adelantar seguridad, recuperación SQL, concurrencia, calidad de datos o causalidad cuando el incremento lo requiera. Revisar prioridades tras cada entrega importante.

**Siguiente actuación (30/12/2026): validar la recepción real del informe HTML automático con el siguiente cron natural de juan.** SCHED-03.D desplegado en TradingCorePro `5a844c7` y correo manual real confirmado por el responsable; HIST-02 cerrado y horario 20:00 validado en producción con tandas 66/67; piloto original SCHED-03.C validado. Recepción del correo del 29 confirmada y cron del 30 completado con correo=sent (código anterior); datos SQL, velas, instantáneas y retención actual comprobados en cierre HIST-02.5. Próxima ejecución programada 31/12 a las 20:00; comprobar HTML, estado, vela, instantáneas SQL y retención, sin duplicar sesiones. No reiniciar servicios por documentación. SQL-01 es el siguiente desarrollo; WARM-01 le seguirá. europa queda como usuario de pruebas en ENVY y TradingCorePro. CARTERA-01/02 y demás incrementos se priorizarán según necesidades, sin exigir completar SCHED íntegramente.


## Planificación vigente acordada (14/12/2026; estado actualizado 22/12/2026)

FUND-01A.5 cerrado y consolidado en `eb67bed`, según confirmación del responsable. La referencia de validación previa permanece en el handoff. Esta planificación prevalece sobre los órdenes y próximos pasos históricos, sin eliminar sus evidencias ni los pendientes residuales. MOM-01 e HIST-01 finalizados y desplegados en TradingCorePro.

| Orden | ID | Entrega prevista |
|---:|---|---|
| 1 | MOM-01 | Finalizado y desplegado en TradingCorePro; referencia de cierre `efda212`. |
| 2 | HIST-01 | Finalizado y desplegado en TradingCorePro (22/12/2026, `d106f3b`); métricas, listado y detalle validados. |
| 3 | FUND-02 | Cobertura, continuidad, vigencia y suficiencia EPS. |
| 4 | DATOS-01 | Diagnóstico de calidad OHLCV. |
| 5 | FUND-03 | Contrato de datos y evaluación de proveedores. |
| 6 | FUND-07.1 | Atomicidad y concurrencia de archivos fundamentales. |
| 7 | FUND-04/05/06 | Nuevas métricas e históricos fiables por métrica. |
| 8 | FUND-07 restante | Actualización independiente, reintentos y seguimiento. |
| 9 | FUND-08 | Nuevas valoraciones y filtros opcionales. |
| 10 | MOTOR-02/03 | Auditorías residuales, sin duplicar MOTOR-01; pendientes gráficos aplicables. |
| 11 | SQL-01/02 | Respaldo y recuperación; adelantar ante migraciones, borrados reales o intervenciones de riesgo. |
| 12 | SCHED-01/02/03 | Scheduler y correo. |
| 13 | RET-01/02 | Retención y auditoría de posibles duplicados. |
| Transversal | MANT | Medición, rendimiento y mantenimiento. |
| Futura | CARTERA-01..10 | Selección, simulación y gestión de carteras. |

Orden flexible, acordado como planificación general, no como aprobación de implementación, fórmulas, interfaces ni calendario. FUND-07.1 identifica la parte de seguridad adelantada; el alcance interno de FUND-07 se concretará en su conversación. Preservar todos los IDs existentes.

### Nuevos bloques

- **MOM-01:** ROC del cierre y EMA del ROC, 14/9 configurables, señales y filtros, interfaz, gráficos y CSV. Validado en ENVY con 654 pruebas y tandas diarias/semanales. No ampliar reconstrucción de históricos antiguos. Consolidado y desplegado (14/12/2026, `efda212`). Variantes de fuente, múltiples instancias y umbrales avanzados aplazados.
- **WARM-01 (alcance revisado el 30/12/2026; independiente, no implementado):** segundo desarrollo, tras SQL-01. Calcular indicadores desde la primera vela del histórico descargado disponible hasta el corte correspondiente, sin definir calentamientos específicos por indicador; advertir si el histórico previo es insuficiente. Separar datos de cálculo, inicio operativo sin órdenes previas y evaluación/métricas (incluido B&H) en el intervalo solicitado, sin sesgo de anticipación. Preservar configuraciones y resultados históricos sin precalentamiento; asegurar coherencia de gráficos con señales realmente utilizadas, manual, Scheduler y CSV, y trazabilidad de fechas/cobertura. Coordinar con DATOS-01; no modificar únicamente el gráfico ni integrarlo en HIST-02.4.2, concretar diseño y pruebas en su conversación. No implica autorización de despliegue.
- **HIST-01:** diagnóstico y optimización SQL, métricas nativas persistidas por activo, listado ordenable compacto con resumen fijo, modal de cinco pestañas, agrupación por trade_tag, filtro ACT_SL, posición final, configuración y gráfico independiente. Validados en ENVY y TradingCorePro (commit funcional `d106f3b`); no se reescriben históricos ni cambian reglas de trading. Se preservan trazabilidad, permisos y exportaciones. Validación y respaldo registrados en PROJECT_HANDOFF.md.

### Entornos y forma de trabajo

Elegir ENVY o servidor al iniciar cada incremento según riesgo funcional y operativo, no solo cambios PostgreSQL. ENVY preferente para migraciones, motor, indicadores, cálculos, concurrencia y pruebas de riesgo; cambios de presentación o documentación de bajo riesgo pueden desarrollarse en el servidor de forma aislada de la instancia activa. Verificar Git y pruebas antes de editar. Validar y autorizar explícitamente la promoción o despliegue; no activar Scheduler ni modificar datos reales sin autorización. Adelantar recuperación SQL cuando corresponda.

Una conversación independiente por incremento; precisar requisitos allí, agrupar comprobaciones independientes en PowerShell y solicitar confirmación solo ante decisiones relevantes o acciones que requieran autorización. Actualizar handoff, roadmap, arquitectura cuando cambien contratos, manual e impacto funcional según corresponda.

**Siguiente funcionalidad vigente: HIST-02.** FUND-02 permanece pendiente; se aplica la prioridad acordada el 26/12/2026. Abrir conversación nueva, consultar el handoff y comprobar Git.


## Estado vigente - FUND-01A.5 cerrado (14/12/2026)

FUND-01A.5: validacion integral completada satisfactoriamente.

Este estado prevalece sobre los checkpoints historicos de retorno
a FUND-01A.5 D.3.3 y los bloques posteriores.

- 83480 registros conciliados con SQL.
- 13627 reconstrucciones independientes.
- 206881 comprobaciones matematicas.
- 149 registros MOTOR-01 validados.
- Cero discrepancias fundamentales y SQL.
- Regresion de referencia: 600 pruebas superadas.
- Sin cambios funcionales ni despliegues adicionales.

Las limitaciones y decisiones de aceptacion se encuentran en
PROJECT_HANDOFF.md.

Se mantienen los bloques pendientes y las prioridades originales.
La escritura atomica y concurrencia de archivos fundamentales
se trataran como mejora independiente, coordinada con FUND-07.

Siguiente paso: revisar las prioridades de desarrollo pendientes
y seleccionar el siguiente bloque en una conversacion independiente.

## Estado vigente - INC-GRAF-01 validado (08/12/2026)

INC-GRAF-01 implementado, validado y consolidado en desarrollo: `264f1b5`. 600 pruebas superadas; validación ZTS 7/8/9 y nueva
XLF 10, consulta sin cambios SQL acreditada por huellas SHA-256, nueva tanda
sin HTML persistido. Gráfico nativo, Equity, EMA, Compra/Venta, stops y
contraste histórico operativos. Límites: históricos anteriores a MOTOR-01,
SLR.MC/SAB.MC no revalidados, rendimiento intradiario y validación fundamental
específica pendientes. Ver handoff para evidencia y retención.

**Siguiente bloque: FUND-01A.5 D.3.3**, verificador CSV de referencia de
83647 filas; después D.4-D.7, E, F, G, H. DATOS-01 pendiente de priorización;
CARTERA sigue como visión futura. Sin autorización de despliegue ni Scheduler.

## Estado vigente - MOTOR-01 e INC-GRAF-01 (08/12/2026)

Prevalece sobre las propuestas históricas inferiores. MOTOR-01 consolidado
funcionalmente en ENVY (`b3b6b34`, rama `feature/deduplicacion-tandas`, limpio).
586 pruebas superadas (13 s; 13 avisos esperados), auditorías ZTS y validación
web/SQL/CSV/JSON de operaciones cerradas y abiertas. Sin despliegue.

| Bloque ejecutado | Estado y referencia |
|---|---|
| MOTOR-01.1 Historial económico | Validado; compras rechazadas, PnL, comisiones, contexto y ACT_SL. |
| MOTOR-01.2 Protección y ejecución | Validado; stops nativos, causalidad, ambos modelos, posiciones abiertas; .1/.2 en `28bb168`. |
| MOTOR-01.3 Integración y trazabilidad | `5d0d0a6`; selector, SQL, CSV/JSON y versión `motor01_native_v1`. |
| MOTOR-01.4 Validación y ajustes | `b3b6b34`; configuración efectiva y pruebas Scheduler; 586 tests. |

Pendientes residuales: prueba visual de ajustes .4, ejecución programada real
del Scheduler y correo (no activar sin autorización), revisión de presentación
de comisión abierta/último cambio y manual/impacto antes de promoción.
Coordinar MOTOR-02/03 con lo ya realizado; no declarar cobertura universal.

**Próximo bloque concreto: INC-GRAF-01** (conversación nueva).

- Revalidar diagnóstico contra código vigente. Regeneración fiel a estrategia
  guardada, sin mezclar configuración actual ni alterar historial SQL.
  No guardar HTML completo, no generar tandas/correos al visualizar.
  Si el recálculo difiere, distinguirlo del resultado histórico. No se exige
  compatibilidad gráfica retroactiva ni se autoriza borrar datos existentes.
- Preservar gráfico nativo completo, operaciones efectivas y posiciones
  abiertas, patrimonio incluso sin operaciones cerradas; señales pendientes
  diferenciadas. Capa de stop escalonada opcional con motivo, fechas de
  cálculo/vigencia, sin anticipación y limitada a duración de posición.
- Verificación con tandas ZTS 7/8/9 y casos originales. No reactivar cierre
  artificial para resolver representación. Probar lectura sin efectos SQL.

Después retomar FUND-01A.5 **D.3.3** (CSV global 83.647 filas), D.4-D.7,
E, F, G, H y prioridades originales; revisar temporalidad de campos de
ejecución/fundamentales sin invalidar automáticamente evidencia anterior.
DATOS-01 pendiente de priorización. CARTERA-01..10 sigue aprobada como visión
futura, no implementada. Mantener separación entre simulación por activo,
cartera multiactivo con capital compartido y cartera real. Detalle y evidencias
en [handoff](../PROJECT_HANDOFF.md) y [arquitectura](../ARCHITECTURE.md).

## MOTOR-01 - modelo objetivo aprobado (07/12/2026)

Esta sección actualiza las decisiones históricas inferiores sin eliminar
prioridades ni checkpoints. Estado: diseño aprobado, implementación pendiente.
ENVY `1b79b42`, rama `feature/deduplicacion-tandas`, árbol limpio confirmado;
506 pruebas de referencia. Diez pruebas nativas adicionales (22 escenarios
acumulados); evidencia y límites en [handoff](../PROJECT_HANDOFF.md).

Contrato: Close/Open principal, Close/Close comparativo identificado;
stop nativo intravela causal; sin cierre artificial en modelo operativo;
valoración a mercado de abiertas; historial económico único enriquecido
con contexto y ACT_SL. Identificar versión/modelo sin alterar históricos.

| Incremento | Alcance y aceptación |
|---|---|
| MOTOR-01.1 | Historial único; órdenes rechazadas no son compras; conservar contexto y ACT_SL. |
| MOTOR-01.2 | Stops nativos, igualdad, recuperación, gaps, causalidad y casos límite. |
| MOTOR-01.3 | Close/Open y referencia Close/Close; abiertas y pendientes sin liquidación ficticia. |
| MOTOR-01.4 | PnL, comisiones, retornos y valoración a mercado coherentes. |
| MOTOR-01.5 | Integración SQL, gráficos y exportaciones verificadas. |
| MOTOR-01.6 | Modelo/versionado trazable; diseñarlo desde .1. |
| MOTOR-01.7 | Estrategias reales comparadas, pruebas específicas y regresión completa. |

Coordinar MOTOR-02/03 sin duplicar alcance. No iniciar CARTERA durante
MOTOR-01. Preservar INC-GRAF-01 y retorno FUND-01A.5 D.3.3; DATOS-01
pendiente de priorización. Mantener prioridades originales.

## CARTERA - evolución futura aprobada (sin implementación)

Objetivo: seleccionar activos, evaluar estrategias con capital compartido
y gestionar las inversiones reales del usuario sin confundirlas con la
simulación. IDs de planificación siguientes sujetos a revisión de alcance
antes de cada bloque. No constituyen compromiso de calendario.

| ID | Alcance y criterio de cierre futuro |
|---|---|
| CARTERA-01 | Universos configurables; criterios y composición reproducibles por fecha. |
| CARTERA-02 | Ranking fundamental/técnico y radar; margen de seguridad, Full Ratio y fortaleza trazables. |
| CARTERA-03 | Backtesting multiactivo; capital compartido y prioridad de señales simultáneas verificables. |
| CARTERA-04 | Dimensionamiento y riesgo; límites de exposición, liquidez y concentración comprobados. |
| CARTERA-05 | Cartera real; movimientos manualmente confirmados y posiciones reconciliables. |
| CARTERA-06 | Diario; motivos de compra/venta, notas, stops y vínculo opcional a señales. |
| CARTERA-07 | Contabilidad real; compras sucesivas, ventas parciales, costes, flujos y PnL verificables. |
| CARTERA-08 | Comparación real/simulada/benchmark con ajuste de flujos y periodos. |
| CARTERA-09 | Scheduler de oportunidades y protección; alertas a vela cerrada sin asumir ejecución real. |
| CARTERA-10 | Importación/conciliación opcional con bróker, sin duplicar movimientos. |

Dependencias: MOTOR-01, calidad OHLCV (DATOS-01) y validación fundamental
(FUND-01A.5 y bloques aplicables) antes de validar simulaciones de cartera.
Evitar sesgo de supervivencia y uso retrospectivo de fundamentales.
Cartera real puede diseñarse independientemente de CARTERA-03; no requiere
esperar a un motor multiactivo completo. Integración posterior con SCHED.
Mantener el orden de retorno vigente; revisar prioridad concreta al cerrar
los bloques actuales. Arquitectura objetivo en [arquitectura](../ARCHITECTURE.md).
Revisar manual, ayudas e impacto funcional en cada bloque; no desplegar ni
activar Scheduler por esta aprobación de diseño.

## MOTOR-01 - avance de auditoría y contrato operativo (07/12/2026)

- Estado: diagnóstico experimental avanzado, no cerrado. ENVY
  `feature/deduplicacion-tandas`, HEAD `7866c14`, árbol limpio verificado
  al inicio, dos stashes preservados; 506 pruebas en 16,13 s como referencia.
  Código equivalente a 43f7f13; Python 3.13.7, backtesting.py 0.6.5.
- Seis pruebas aisladas y seis con System/runner real: divergencia de
  comisiones/PnL manual frente al motor, stop intravela e igualdad no
  detectados, compra registrada pese a cancelación y cierres artificiales
  sin venta manual. Evidencia y límites en [handoff](../PROJECT_HANDOFF.md).
  Persistencia SQL efectiva y alcance histórico aún no verificados.
- Requisito acordado: señales y cálculo de stop a vela cerrada, ejecución
  manual por el usuario; stop a mercado previamente activo puede ejecutarse
  intravela (Low <= stop en largos), incluso con recuperación al cierre.
  Priorizar detección de venta y motivo sobre precisión de precio, con
  estimación coherente de gaps y costes. No aplicar stops retroactivamente.
  Distinguir cartera real y simulada, y cierre estadístico de señal de venta.
- Próximo paso: diseño y aprobación del contrato señal/orden/ejecución,
  stop vigente y trazabilidad; pruebas reproducibles A-F y casos límite;
  conciliación motor/SQL/CSV. Coordinar MOTOR-02/03; sin cambio aprobado
  de Close/Close, finalize_trades ni arquitectura. Revisar requisitos de
  Scheduler/correo en SCHED, sin activarlo ahora.
- Sin cambios funcionales, escrituras SQL de prueba ni despliegue. Mantener
  INC-GRAF-01 en pausa y DATOS-01 pendiente. Retorno obligatorio tras la
  interrupción: FUND-01A.5 D.3.3, CSV global de 83.647 filas y bloques
  pendientes, sin perder las validaciones anteriores.

## Actualización vigente - 07/12/2026: pausa técnica y retorno al plan principal

Esta actualización prevalece sobre los estados y próximos pasos históricos
inferiores sin eliminar ni sustituir las prioridades acordadas.

- Referencia verificada: ENVY `feature/deduplicacion-tandas`, HEAD
  `ff6258c`, árbol limpio antes de editar documentación, dos stashes
  conservados; 506 pruebas en 16,13 s. TradingCorePro `main` en
  `ff6258c`, sin cambios rastreados; un stash y dos scripts locales
  sin seguimiento preservados. Despliegue del 04/12 comunicado.
  Diagnóstico posterior sin cambios funcionales ni nuevo despliegue.
- FUND-01A.4 consolidado en `43f7f13`; FUND-01A.5 sigue abierto.
  A/B/C completados para las muestras; D en curso, E y H parciales,
  F y G pendientes. Retorno exacto: D.3.3, extender verificador
  independiente a `HISTORIAL_GLOBAL_SISTEMA (3).csv` (83.647 filas);
  luego D.4-D.7, E, F, G y H. Conservar evidencia previa y revisar
  su vigencia si cambia el motor. Detalle en [handoff](../PROJECT_HANDOFF.md).
- Interrupción temporal acordada: investigar MOTOR-01, volver a
  INC-GRAF-01, retomar FUND-01A.5 y continuar prioridades originales.
  DATOS-01 pendiente de priorización, no implica alterar el orden
  restante. MOTOR-01/02/03 ya existen; se mantienen sus IDs y alcance
  diferenciado. No dar por cerradas las tareas por superar la suite.

| ID | Estado actual | Próximo paso y aceptación |
|---|---|---|
| FUND-01A.5 | Cerrado tecnicamente | Validacion integral satisfactoria el 14/12/2026. Cero discrepancias fundamentales y SQL. |
| MOTOR-01 | Próxima conversación | Tests offline con OHLC válidos: señal, vela, precio ejecutado, trades y métricas coherentes; gaps y causalidad. |
| MOTOR-02 / MOTOR-03 | Pendientes | Coordinar costes, stops, posición inicial, cierres finales y regresiones con MOTOR-01; no cambiar modelo de ejecución sin aprobación. |
| INC-GRAF-01 | Diagnóstico avanzado, en pausa | Reejecutar estrategia guardada con parámetros fieles, gráfico nativo completo, sin HTML en SQL ni modificación del historial al visualizar. No exigir compatibilidad gráfica retroactiva; no borrar datos existentes. Distinguir recalculado de histórico; aviso y retirada de nuevos snapshots pendientes de diseño. |
| DATOS-01 | Pendiente de priorización | Distinguir gaps reales, velas ausentes e inválidas; verificar cobertura, calendario, intervalo, zona horaria y fecha final; no inventar precios. |

La prueba aislada de backtesting.py 0.6.5 confirmó diferencias de precio
de salida entre Close/Close, Close/Open y stop nativo ante gap; repetir
con OHLC consistentes y con la estrategia real antes de concluir.
No se ha demostrado aún la causa concreta de las anomalías gráficas
ni la existencia de divergencias de ejecución en TradingCore.
No hay cambios de arquitectura ni nuevo modelo de ejecución aprobado.

Actualizar documentación de impacto y usuario al cerrar las correcciones,
si procede. Mantener todos los incrementos FUND, MOTOR, SQL, SCHED, RET
y MANT previstos más abajo; conservar restricciones de recuperación,
consentimiento, scheduler y despliegue autorizado.

## FUND-01A.4 - Ayudas y Manual de Usuario validados (03/12/2026)

- ENVY: ayudas de ambas exportaciones, 26 columnas fijas y 271 claves
  dinamicas de la muestra global, distribuidas en 12 familias desplegables.
  Manual de Usuario actualizado (24.1 y 24.2); distingue parametros
  vigentes, historicos, internos y de efecto no acreditado.
- 6 pruebas especificas en 0,21 s; 506 generales en 11,68 s.
  Seis comprobaciones visuales finales confirmadas por el usuario,
  incluida la visibilidad por rol. Sin cambios en motor ni contrato CSV.
- Estado: validado en ENVY, pendiente de commit autorizado; referencia
  `a97a4ef`, rama `feature/deduplicacion-tandas`.
- Siguiente: FUND-01A.5, validacion integral en ENVY. Mantener pendientes
  la compatibilidad con consumidores externos y la concurrencia de caches.
  Produccion sin modificar; despliegue solo con autorizacion expresa.

## FUND-01A.3 - Integracion consolidada (03/12/2026)

- Contrato definitivo aprobado: ampliar ambas descargas existentes.
  Individual: 26 columnas. Global: 26 fijas mas los parametros
  dinamicos originales (297 en la muestra). Ocho metricas y siete
  campos de trazabilidad al final; sin nuevas rutas ni botones.
- Sustituye la propuesta de descarga independiente y de 34 columnas.
  Los 23 campos del modulo siguen disponibles en modo detallado;
  las rutas usan el modo de exportacion de 15 campos.
- ENVY: 75 pruebas especificas y 500 generales superadas.
  Validacion real: 4.840 operaciones individuales y 83.647 globales.
  CSV global identico por SHA-256 antes y despues de la ultima
  optimizacion; individual identico salvo Usuario (usuario de sesion).
- Individual: 47,37 a 3,16 MB, aproximadamente 11 a 8 segundos.
  Global: 154,36 MB, algo mas de un minuto. La optimizacion interna
  no ha demostrado mejora adicional de tiempo; memoria no medida.
- Estado: integracion funcional validada y consolidada en `beb3aec`,
  rama feature/deduplicacion-tandas; arbol limpio confirmado tras el commit.
- Siguiente: FUND-01A.4, ayuda contextual de ambas descargas y Manual
  de Usuario; despues FUND-01A.5, validacion integral en ENVY.
- Produccion sin modificar; despliegue solo con autorizacion expresa.


## Seguimiento FUND-01A.2 - 03/12/2026 (historico)

- Modulo auxiliar de reconstruccion implementado y validado.
- 57 nuevas pruebas especificas superadas.
- Regresion completa: 482 pruebas superadas en 13,62 s.
- Validacion real inicial: 32 reconstrucciones.
- Validacion real de mejoras: 13/13 comprobaciones correctas.
- Incorporados avisos de antiguedad EPS, motivos precisos
  de ausencia del PER y clasificacion de errores de fuente.
- Contrato inicial de 34 columnas (esquema exportado sustituido por
  FUND-01A.3); formulas conservadas.
- Consolidado posteriormente en 55b86ae.
- Siguiente en aquel momento: FUND-01A.3, integracion web y pruebas.
- Pendientes ayuda contextual, manual, validacion integral
  y autorizacion de despliegue en TradingCorePro.


## Seguimiento FUND-01A - 03/12/2026 (historico)

- Estado: en desarrollo; diagnostico completado y contrato aprobado.
- Referencia ENVY: 44e5a76, rama feature/deduplicacion-tandas,
  arbol limpio, dos stashes conservados y 425 pruebas en 13,34 s.
- Entrega inicialmente acordada (sustituida por FUND-01A.3): nueva exportacion individual enriquecida
  de 34 columnas (11 originales y 23 nuevas), independiente
  del filtro fundamental y sin alterar las exportaciones actuales.
- Reconstruccion temporal conservadora desde caches locales,
  con trazabilidad y tratamiento explicito de datos ausentes.
  No equivale a una instantanea historica verificada.
- Sin cambios de motor, estrategias, resultados o esquema SQL.
- Ayuda contextual y Manual de Usuario obligatorios.
- Contrato detallado y diagnostico en PROJECT_HANDOFF.md.
- Secuencia: registro documental, modulo auxiliar, integracion
  web, ayudas/manual y validacion integral en ENVY.
- Siguiente incremento en aquel momento: FUND-01A.2.
- Produccion: no desplegado en esta sesion.
  Requiere autorizacion expresa y validacion independiente.


Actualización: 07/12/2026. Audiencia: administración y desarrollo.

## 1. Propósito y punto de partida

Plan vivo de prioridades, entregas incrementales y continuidad. El [handoff](../PROJECT_HANDOFF.md) registra el estado técnico; la [arquitectura](../ARCHITECTURE.md) define los contratos; el [impacto funcional](../Summaries/IMPACTO_FUNCIONAL_EVOLUCION_TRADINGCORE.md) registra efectos sobre usuarios y estrategias. No duplicar el historial de commits.

Estado de referencia: ENVY, rama `feature/deduplicacion-tandas`, commit funcional `beb3aec` de FUND-01A.3, árbol limpio confirmado tras ese commit, 500 pruebas superadas en 13,68 s. Reconfirmar Git y stashes al iniciar cada sesión. Producción no modificada; no inferir que sus funcionalidades coinciden con ENVY.

## 2. Prioridades vigentes acordadas

| Orden | ID | Línea | Situación inicial | Próximo incremento |
|---|---|---|---|---|
| 1 | FUND | Datos fundamentales | EPS normalizado existente; diagnóstico realizado | FUND-01A |
| 2 | MOTOR | Motor y backtesting | Validación parcial; auditoría pendiente | MOTOR-01 |
| 3 | SQL | Respaldo y recuperación | Copia lógica existente, restauración no probada | SQL-01 |
| 4 | SCHED | Scheduler y correo | Monitorización validada parcialmente; ejecución no auditada | SCHED-01 |
| 5 | RET | Retención de tandas | Retención con consentimiento existente; nuevo valor por defecto pendiente | RET-01 |
| Revisable | MANT | Observabilidad, rendimiento y mantenimiento | Línea recuperada del plan anterior | MANT-01 |

Orden flexible: se puede cambiar de línea tras un incremento estable, o pausar dejando un punto de recuperación verificable. Si se prevén migraciones SQL o eliminaciones reales, adelantar la prueba de recuperación correspondiente. No activar scheduler/correo antes de su revisión. La seguridad y la causalidad no se posponen si son requisitos del incremento actual.

## 3. Incrementos propuestos

Los identificadores son estables; el orden interno y el alcance se acuerdan al iniciar cada incremento. Todos los incrementos de esta tabla son **propuestos**, no funcionalidades nuevas ya implementadas ni compromisos de despliegue. Los estados de producción deben verificarse aparte.

| ID | Entrega mínima / valor | Dependencia y aceptación |
|---|---|---|
| FUND-01 | Auditoría de datos, código, cobertura y necesidades; elegir primera mejora útil | Inventario real sin cambios ni llamadas externas innecesarias; diagnóstico y alcance consensuados |
| FUND-01A | CSV de compras y ventas enriquecido con fundamentales existentes y guía de todas las columnas | FUND-01; ambas exportaciones existentes, sin cambiar estrategias ni consultar proveedores; validar causalidad, datos ausentes, permisos, compatibilidad y despliegue |
| FUND-02 | Cobertura EPS comprensible: suficiencia, continuidad y vigencia | FUND-01; distinguir periodos ausentes, discontinuos y fechas no verificadas; no alterar fórmulas |
| FUND-03 | Evaluación de proveedores y contrato mínimo de datos para una nueva métrica | FUND-01; identidad emisor/activo, moneda, unidad, periodicidad, origen, publicación y revisiones; evaluar cuotas y cobertura |
| FUND-04 | Primera métrica adicional consultable en el dashboard, sin modificar estrategias | FUND-03; elegir métrica por utilidad y cobertura; trazabilidad, pruebas offline y compatibilidad |
| FUND-05 | Añadir ingresos, OCF y CapEx uno a uno; FCF cuando los datos sean comparables | FUND-04; validar signo, unidad, moneda y periodo; separar casos sectoriales; no inventar datos |
| FUND-06 | Histórico fiable por métrica, objetivo de 20 trimestres consecutivos | Contrato FUND-03; verificar cobertura y disponibilidad temporal, distinguir revisiones y faltantes |
| FUND-07 | Actualización independiente, persistencia segura y reintentos | Auditoría de concurrencia; adelantar protecciones si se requieren antes; conservar fallback hasta validar equivalencia |
| FUND-08 | Nuevas valoraciones/filtros opcionales, una capacidad por entrega | Datos fiables y pruebas temporales; preservar PER/LTM/PER M5Y/MoS/Full Ratio hasta aprobar cambios |
| MOTOR-01 | Auditoría de señal, vela y precio efectivo | Casos reproducibles con datos fijos; distinguir decisión y ejecución |
| MOTOR-02 | Auditoría de rentabilidad, costes, stops y posición inicial | MOTOR-01; casos límite y coherencia SQL/gráfico |
| MOTOR-03 | Regresiones de OR/AND, causalidad y compatibilidad EMA histórica | Pruebas independientes; corregir solo defectos demostrados |
| SQL-01 | Consultar copias, validar restauración en clúster aislado y permitir eliminación individual confirmada | Nunca restaurar sobre producción ni clúster activo; verificar inventario, roles y relaciones |
| SQL-02 | Procedimiento reproducible de backup y recuperación | SQL-01; validar integridad, periodicidad y conservación |
| SCHED-01 | Diagnóstico de tareas Windows, PID/estado, permisos y jobs | Solo lectura; verificar endpoints y destinatarios sin enviar correo |
| SCHED-02 | Ejecución controlada y recuperación de errores | SCHED-01; evitar duplicados, probar concurrencia y estados sin proveedores reales |
| SCHED-03 | Notificación y programación fiables | SCHED-02; validar destinatarios con transporte simulado antes de habilitar |
| RET-01 | Revisar retención existente y proponer cinco tandas por defecto editables | Preservar preferencias, consentimiento y ausencia de borrado retroactivo |
| RET-02 | Validar límites, aislamiento y eliminación transaccional | RET-01; recuperación SQL probada antes de borrados reales; pruebas de concurrencia e IDs |
| MANT-01 | Medir tiempos, logs, cachés y artefactos | Línea base reproducible; sin modificar resultados |
| MANT-02 | Optimizar un cuello de botella a la vez | MANT-01; equivalencia de resultados y medición antes/después |
| MANT-03 | Retirar legacy de forma controlada y separar utilidades | Compatibilidad y cobertura demostradas; no retirar fallback fundamental prematuramente |

## 4. Desarrollo incremental y seguimiento

- Elegir la menor entrega que aporte valor real o reduzca un riesgo comprobable; no esperar a completar toda la línea para considerar su despliegue autorizado.
- Antes de editar, revisar estado Git, stashes, código y pruebas vigentes. Una conversación por incremento o alcance coherente; agrupar consultas relacionadas si el usuario lo solicita.
- Conservar contratos, preferencias y datos; evitar cambios ajenos. Probar sin proveedores externos reales cuando corresponda.
- Estados de trabajo: propuesto, planificado, en desarrollo, en pausa, en validación, validado en ENVY, descartado. Registrar el despliegue separadamente: no verificado, no desplegado, desplegado y verificado. Nunca deducir despliegue de un commit local.
- Al iniciar o pausar: registrar ID, objetivo, alcance mínimo, dependencias, criterios de aceptación, estado, rama/commit verificado, archivos/pruebas relevantes, decisiones, riesgos, siguiente acción y estado de producción. Mantener el árbol estable o documentar cambios pendientes; no aplicar/eliminar stashes sin permiso.
- Al cerrar: pruebas específicas y generales pertinentes, validación funcional, diff limpio, revisión de ayudas/manual, impacto funcional (también si no se espera impacto), handoff y roadmap actualizados. Arquitectura solo si cambian contratos. Commit, merge, tag y push únicamente cuando procedan y estén autorizados.
- Prioridades revisables en cualquier momento; conservar IDs e incrementos aplazados. No imponer fechas ficticias.

## 5. Hitos anteriores y pendientes recuperados

El plan original registró manual de usuario, acceso por rol, MACD, contratos UI/configuración/motor, tests combinados, arranque/parada web y primera capa fundamental como cerrados. No equivalen a auditoría integral actual. Las mejoras EMA, diagnóstico de posición inicial, persistencia/retención y migración a ENVY constan en el handoff. Mantener los pendientes de UX fundamental (acciones, mensajes, ayudas), compatibilidad Q0/Q3 y FR legacy, cobertura, diagnóstico y rendimiento. Revisar documentación de usuario y ayudas en cada entrega. El informe histórico de auditoría orienta FUND-01 y MOTOR-01, pero sus hallazgos requieren revalidación.

## 6. Próxima conversación

**FUND-01 — diagnóstico y alcance consensuados (03/12/2026).** Siguiente conversación: FUND-01A, CSV de operaciones enriquecido con fundamentales.

Cada incremento funcional requiere validación en ENVY, revisión de diferencias con producción, respaldo y procedimiento de reversión cuando proceda, autorización explícita, despliegue controlado en TradingCorePro y validación allí. No trasladar datos, secretos ni cambios ajenos. El cierre de un diagnóstico sin cambios funcionales no exige despliegue.

FUND-01A: conservar columnas existentes; una fila por compra/venta; añadir EPS, LTM EPS, variación LTM EPS, PER, PER M5Y, desviación PER, MoS, Full Ratio y trazabilidad (periodo fiscal, publicación, proveedor, antigüedad y estado). Ayuda contextual junto a la descarga y Manual de Usuario con definición, unidad, fórmula cuando proceda, ejemplo, interpretación, valores vacíos y límites de todas las columnas. La exportación individual de tanda y reconstrucción al descargar son el diseño inicial propuesto, sujeto a verificación. Identificar reconstrucciones; no presentar datos revisados como instantáneas originales; omitir métricas sin disponibilidad temporal justificable. No modificar decisiones de trading ni requerir activar el filtro fundamental. Sin migración SQL prevista; no introducir nuevas métricas en esta entrega.

## 7. Referencia histórica del plan original

El texto siguiente conserva el contenido íntegro del plan de septiembre (última actualización declarada 29/09/2026). Sus prioridades, rutas históricas y referencias a `main`, puertos y validaciones describen aquel momento, no instrucciones vigentes. Las secciones 1–6 anteriores prevalecen. Los nombres de documentos retirados se conservan aquí como referencias históricas, no enlaces activos.

# Plan de siguientes pasos - TradingCore

Última actualización: 29/09/2026

## 1. Objetivo

Definir una secuencia de trabajo corta, verificable y documentada para continuar la evolución de TradingCore después del cierre de la fase de documentación y ayudas contextuales.

Este documento es un **plan vivo**. Debe actualizarse cuando se identifiquen nuevas tareas relevantes, nuevas funcionalidades o cambios de prioridad, de forma que refleje siempre el trabajo pendiente real y el orden acordado.

La prioridad general es reducir deuda funcional y documental antes de añadir nuevas capacidades: primero asegurar que cada tipo de usuario dispone de la documentación adecuada; después validar contratos entre UI, configuración y motor; reforzar tests y operación; y finalmente abordar mejoras de datos, rendimiento o nuevas estrategias.

## 2. Punto de partida

Estado consolidado a 19/09/2026:

- `main` limpio y actualizado tras cerrar el bloque MACD.
- Ayudas contextuales disponibles en Global, EMA, RSI, MACD, ATR, Estocástico, Bollinger y Volumen/MoS.
- Manual de Usuario creado en `docs/User/MANUAL_USUARIO_TRADINGCORE.md`.
- Acceso documental reorganizado por rol: el usuario normal accede al Manual de Usuario y el administrador conserva acceso completo a `docs/`.
- Índice, README y convenciones documentales actualizados para reflejar la separación por audiencia.
- Tests web de autorización documental actualizados y validados (`40 passed`).
- Revisión funcional de MACD completada:
  - `macd_buy_logic` y `macd_sell_logic` se consumen directamente en el motor;
  - `Cruce Up`, `Histograma Buy`, `Cruce Down`, `Histograma Sell` y `None` tienen comportamiento explícito;
  - `MACD activo + Compra=None` ya no desplaza indebidamente el fallback B&H;
  - corregido el orden de parámetros `window_slow` / `window_fast` al inicializar MACD con `ta`;
  - tests unitarios de señales técnicas validados (`32 passed`);
  - ayuda contextual, Manual de Usuario y guía de combinación de indicadores actualizados.
- Commit de documentación y acceso por rol: `f9b8dc5 docs: crear manual de usuario y restringir acceso por rol`.
- Commit de cierre MACD: `6ad2d9e fix: alinear MACD entre interfaz y motor`.
- Plan de trabajo versionado en `docs/Plans/`.

La arquitectura fundamental normalizada, actualización Yahoo, bootstrap histórico AV, disponibilidad anti-look-ahead, integración del backtest, fallback parcial separado, dashboard de solo lectura y ayudas contextuales están implementados y documentados. El siguiente bloque técnico pendiente es observabilidad, rendimiento, scheduler y retirada controlada de componentes legacy.

## 3. Prioridad 1 - Crear un verdadero Manual de Usuario [COMPLETADA]

### Motivo

Los usuarios normales de TradingCore:

- acceden únicamente a la interfaz web;
- no tienen acceso al código fuente;
- no arrancan ni detienen la aplicación;
- no administran PostgreSQL, Git, PowerShell, scheduler, ramas ni despliegues;
- necesitan instrucciones completas para usar la aplicación desde la UI.

El administrador, en cambio, tiene acceso al código y a la operación del sistema y debe poder consultar toda la documentación técnica y operativa.

### Trabajo

1. Crear `docs/User/MANUAL_USUARIO_TRADINGCORE.md`.
2. Redactarlo desde el punto de vista exclusivo de un usuario de la web, sin requisitos técnicos de administración.
3. Incluir, como mínimo:
   - acceso e inicio de sesión;
   - recorrido completo por la interfaz;
   - configuración global;
   - explicación de EMA, RSI, MACD, ATR, Estocástico, Bollinger, Volumen y MoS;
   - combinación de indicadores, señales y filtros;
   - guardado y recuperación de configuraciones;
   - selección de símbolos;
   - lanzamiento y seguimiento de un backtest;
   - interpretación de resultados, operaciones y gráficos;
   - historial;
   - notificaciones;
   - documentación y ayudas contextuales;
   - problemas frecuentes;
   - glosario.
4. Reutilizar como fuente las ayudas contextuales y guías funcionales ya validadas, evitando duplicar explicaciones contradictorias.
5. Separar claramente la documentación de usuario de la documentación técnica/administrativa.

### Criterio de cierre

Un usuario sin conocimientos de Python, Git, PostgreSQL ni administración de servidores puede utilizar TradingCore únicamente con el manual y la ayuda contextual de la UI.

**Estado:** completada en `f9b8dc5`.

## 4. Prioridad 2 - Reorganizar el acceso documental por rol [COMPLETADA]

### Objetivo

Alinear la documentación visible con el modelo real de usuarios.

### Modelo objetivo

**Usuario normal:**

- `docs/User/MANUAL_USUARIO_TRADINGCORE.md`;
- ayuda contextual integrada en la UI;
- otros documentos funcionales solo si se decide expresamente que aportan valor al usuario final.

**Administrador:**

- acceso completo a `docs/`;
- README técnico;
- manual operativo;
- arquitectura;
- guías técnicas y funcionales;
- API;
- planes;
- índices;
- cualquier otra documentación de desarrollo, mantenimiento u operación.

### Trabajo

1. Revisar la allowlist de documentación para usuarios normales en `scenarios/BacktestWeb/file_handler.py`.
2. Priorizar el nuevo Manual de Usuario como documento principal.
3. Retirar del acceso normal documentos claramente técnicos, especialmente `QUICK_START_BACKTEST_WEB.md` y `README.md`, salvo decisión posterior en sentido contrario.
4. Mantener acceso total para `admin`.
5. Actualizar `docs/Index/00_INDEX_DOCUMENTACION.md`, `docs/README.md` y las convenciones documentales para reflejar esta separación.
6. Añadir/ajustar tests web de autorización documental por rol.

### Criterio de cierre

El usuario normal solo ve documentación útil para operar la UI y el administrador conserva acceso completo a toda la documentación.

**Estado:** completada en `f9b8dc5`; validación web `40 passed` y comprobación visual realizada.

## 5. Prioridad 3 - Integración funcional de MACD [COMPLETADO]

La correspondencia UI -> configuración -> motor ha quedado validada y corregida.

Estado cerrado:

- compra por cruce alcista MACD/Signal;
- compra por cambio del histograma a positivo;
- venta por cruce bajista MACD/Signal;
- venta por cambio del histograma a negativo;
- `None` desactiva el lado correspondiente;
- Buy & Hold no queda desplazado por MACD si no existe una lógica de compra utilizable;
- tests y ayuda contextual actualizados.

Commit de referencia: `6ad2d9e fix: alinear MACD entre interfaz y motor`.

## 6. Prioridad 4 - Auditoría de contratos UI -> configuración -> motor [COMPLETADO]

La auditoría funcional de Global/Riesgo, EMA, RSI, MACD, ATR, Stochastic, Bollinger, Volumen y MoS se ha ejecutado. Las discrepancias prioritarias se han corregido en commits independientes.

Correcciones cerradas:

- persistencia de booleanos (`atr_enabled`, `margen_seguridad_minimo`, `volume_minimo`) y render explícito de `stoploss_swing_enabled` - `b933e2c`;
- MACD - `6ad2d9e`;
- Stochastic - `5a79719`;
- compra Bollinger y gating B&H - `277a831`;
- MoS mínimo/ascendente y combinación AND - `da92dd7`;
- Volumen basado en V-SMA y tendencia ascendente real - `8809036`.

Validación del cierre de Volumen: `49 passed` en `tests/unit/test_technical_signals.py` y `42 passed` en `tests/web/test_routes.py`.

Pendientes de limpieza o revisión no bloqueantes cerrados posteriormente:

- Bollinger: la UI y documentación ya reflejan que `bb_sell_crossover` puede cerrar por cruce bajista de banda superior o SMA central;
- `bb_window_state`: retirado de la UI al no participar actualmente en la lógica de señales o estados; se conserva en configuración por compatibilidad;
- EMA/RSI: comentarios y docstrings legacy limpiados sin modificar la lógica funcional;
- tests de interacción entre múltiples indicadores y filtros ampliados y consolidados.

## 7. Prioridad 5 - Consolidar tests de lógica combinada

### Objetivo

Cubrir las reglas de interacción entre indicadores, no solo cada indicador de forma aislada.

### Casos prioritarios

- Señales técnicas de compra con lógica OR.
- Filtros globales activos con lógica AND.
- B&H cuando no existen señales técnicas activas.
- Filtro global RSI y su interacción con B&H.
- ATR como filtro de entrada.
- Volumen/MoS como filtros.
- Cierres técnicos con varios indicadores activos.
- Stop base, swing, trailing y break-even sobre una posición ya abierta.

### Especial atención

Mantener documentado el comportamiento real del break-even:

`entry_price * (1 - breakeven_trigger_pct)`

No tratarlo como un disparador de beneficio salvo que el motor se rediseñe explícitamente en el futuro.

### Criterio de cierre

Las combinaciones críticas tienen tests de regresión y los resultados esperados no dependen de interpretación manual.

## 8. Prioridad 6 - Endurecer operación de la aplicación web [COMPLETADA]

### Problema observado

Durante la validación se detectó que una instancia antigua de Flask podía seguir sirviendo plantillas anteriores y provocar diagnósticos falsos.

### Trabajo completado

1. `start_web.bat` identifica el proceso que ocupa el puerto 5000 y muestra su PID y línea de comandos.
2. El arranque se rechaza cuando ya existe un listener en el puerto 5000.
3. `stop_web.bat` localiza primero el propietario real del puerto 5000 y solo termina el proceso si corresponde a `scenarios.BacktestWeb.app`.
4. Si el puerto 5000 pertenece a otra aplicación, el script no termina ese proceso ni detiene PostgreSQL.
5. `scripts/verify.ps1` incorpora una comprobación informativa del estado del servidor web, PID y comando.
6. Se mantiene el control basado en el socket real, sin añadir un fichero PID adicional.

### Validación realizada

- `scripts/verify.ps1`: compilación correcta y `51 passed`.
- La instancia activa fue identificada correctamente por PID y línea de comandos.
- `stop_web.bat` liberó correctamente el puerto 5000 y detuvo PostgreSQL.
- `start_web.bat` levantó de nuevo PostgreSQL y el servidor web con un nuevo PID.
- `/login` respondió con HTTP 200 después del reinicio.

### Criterio de cierre

El operador puede saber de forma inequívoca qué proceso web está activo y reiniciarlo sin dejar instancias antiguas.

## 9. Prioridad 7 - Revisar datos fundamentales y proveedores [COMPLETADA]

### Resultado implementado

- `trading_engine/fundamentals/` contiene el modelo normalizado, store acumulativo por símbolo, proveedores, updater, bootstrap persistente, servicio de orquestación y adaptador de compatibilidad EPS.
- `models.py`, `store.py`, `providers/yahoo.py`, `providers/alpha_vantage.py`, `updater.py`, `bootstrap.py`, `service.py` y `legacy_adapter.py` implementan el modelo y el flujo normalizados.
- Yahoo actualiza fundamentales recientes para la lista explícita configurada. Alpha Vantage usa el endpoint EARNINGS (una llamada por símbolo) para histórico cuando `ALPHA_VANTAGE_KEY` está disponible; sin clave no se solicita bootstrap.
- El bootstrap persiste en `<fundamentals_path>/bootstrap_state.json`; `completed` requiere 20 periodos EPS únicos y no se repite; `partial` (1–19), `quota_blocked` y `error` son reintentables; `no_data` es terminal hasta reset explícito. Si se agota la cuota, se persiste el estado y se detiene el lote.
- `fiscal_date` identifica el periodo fiscal y `reported_date` la disponibilidad, evitando look-ahead. LTM EPS requiere 4 trimestres completos y PER M5Y 20 PER trimestrales válidos.
- `% PER vs PER M5Y = 100 * (PER - PER_M5Y) / PER_M5Y`; baseline inválido o `<= 0` produce NaN. Margen de seguridad = `LTM EPS % - % PER vs PER M5Y`; Full Ratio = `Margen de seguridad / PER`.
- La selección usa una fecha global de mercado: falta métrica requerida = `No evaluable (Datos insuficientes)`; las tres métricas positivas = `Mantener (Atractivo)`; resto = `Desestimar (No cumple criterios)`.
- `Data_Files/Fundamentals/` almacena solo el formato normalizado por símbolo; `Data_Files/Fundamentals_Legacy/` separa `Q*`. El fallback solo consulta símbolos sin EPS normalizado utilizable y combina en memoria, dando prioridad a normalizado si coincide símbolo/periodo.
- `/fundamentals` y `/fundamentals/<symbol>` muestran cobertura EPS por separado de valoración y son de solo lectura. Se añadieron ayudas contextuales en el switch, resumen y detalle; la documentación existente se actualizó para arquitectura, operación y usuario.
- Se añadieron tests offline para store, proveedores, updater, bootstrap, servicio, integración, adaptador, disponibilidad por `reportedDate`, profundidad, fórmulas y selección.

### Compatibilidad pendiente

La retirada de `manage_fundamental_data()` / `download_fundamentals_AlphaV()` y del adaptador de compatibilidad queda para una fase posterior, cuando Full Ratio consuma directamente el formato normalizado y la compatibilidad/resultados hayan sido validados suficientemente. El almacenamiento legacy ya está separado y su fallback limitado a símbolos faltantes.

## 10. Prioridad 8 - Observabilidad, rendimiento y mantenimiento

Solo después de estabilizar la lógica funcional:

- revisar tiempos de backtest y cuellos de botella;
- revisar crecimiento de logs, cachés y artefactos de gráficos;
- validar scheduler y ejecución periódica;
- eliminar código legacy únicamente cuando exista cobertura suficiente;
- mantener separados scripts de producción, diagnóstico, mantenimiento y experimentación.

## 11. Orden de ejecución recomendado

Estado a 27/09/2026:

1. Manual de Usuario y acceso documental por rol - completado.
2. MACD - completado.
3. Auditoría UI -> configuración -> motor - completada.
4. Correcciones Stochastic, Bollinger, MoS y Volumen - completadas.
5. Consolidación documental transversal - completada en `0c8f5a2`.
6. Ampliar tests de lógica combinada - completado.
7. Revisar pendientes menores de Bollinger y limpieza EMA/RSI - completado.
8. Endurecer arranque/parada web - completado.
9. Revisar datos fundamentales y proveedores - completado.
10. [SIGUIENTE] Abordar observabilidad, rendimiento, scheduler y limpieza legacy.

## 12. Gestión continua del plan

El seguimiento no técnico del efecto de cada cambio sobre las estrategias se mantiene en `docs/Summaries/IMPACTO_FUNCIONAL_EVOLUCION_TRADINGCORE.md`. Ese documento es vivo y debe actualizarse al cerrar cada bloque restante del plan, aunque el bloque no tenga impacto funcional esperado sobre los resultados.

Este fichero debe mantenerse actualizado durante el desarrollo.

### Regla de mantenimiento

Cada vez que se incorpore una nueva tarea, mejora o funcionalidad relevante:

1. evaluar si modifica prioridades existentes;
2. añadirla al plan en la sección correspondiente o crear una nueva prioridad;
3. indicar motivo, alcance, trabajo y criterio de cierre;
4. actualizar el orden de ejecución si procede;
5. revisar el impacto en documentación de usuario, documentación técnica, tests y ayudas contextuales;
6. actualizar la fecha del plan;
7. actualizar `docs/Summaries/IMPACTO_FUNCIONAL_EVOLUCION_TRADINGCORE.md` con las implicaciones del bloque para una persona no técnica;
8. versionar el cambio documental en Git.

### Al cerrar una tarea

- marcarla como completada o trasladarla a una sección de hitos cerrados si conviene conservar trazabilidad;
- registrar el commit o hito relevante;
- actualizar el siguiente bloque concreto.

El plan no debe convertirse en un histórico exhaustivo de commits. Su función es mostrar el estado actual, las prioridades y el trabajo pendiente.

## 13. Forma de trabajo

Para cada bloque:

1. Analizar primero el comportamiento actual.
2. Definir alcance exacto antes de modificar código.
3. Actualizar este plan si aparece una nueva tarea o cambia la prioridad.
4. Trabajar en rama específica cuando el cambio no sea trivial.
5. Cambios pequeños y commits temáticos.
6. Ejecutar tests relevantes antes del commit.
7. Ejecutar `git diff --check`.
8. Hacer prueba visual si cambia interfaz o plantillas.
9. Revisar ayuda contextual y documentación antes de cerrar.
10. Merge a `main` solo con rama limpia y validada.
11. No hacer `push` salvo decisión explícita.

## 14. Uso de Copilot

Para controlar consumo de cuota:

- usar Copilot principalmente para cambios de código con alcance bien definido;
- preparar previamente el análisis, archivos afectados y criterios de aceptación;
- evitar prompts exploratorios largos;
- realizar directamente cambios pequeños de documentación, textos, tests simples o correcciones mecánicas cuando resulte más eficiente;
- revisar siempre el diff generado antes de aceptar cambios.

## 15. Definition of Done por bloque

Antes de cerrar cualquier bloque:

```text
[ ] Alcance definido
[ ] Plan actualizado si aplica
[ ] Código implementado
[ ] Tests añadidos o actualizados
[ ] Tests relevantes superados
[ ] git diff --check sin errores
[ ] Prueba visual realizada si aplica
[ ] Ayuda contextual revisada si aplica
[ ] Manual de Usuario revisado si aplica
[ ] Documentación técnica revisada
[ ] Documento de impacto funcional actualizado
[ ] Commit temático realizado
[ ] Rama limpia
[ ] Merge a main realizado cuando corresponda
[ ] Tag/checkpoint creado si el hito lo justifica
```

## 16. Próximo bloque concreto

El siguiente bloque recomendado es **observabilidad, rendimiento, scheduler y limpieza legacy**.

Objetivo inmediato:

1. revisar tiempos de ejecución y puntos de espera del flujo web y del scheduler;
2. vigilar crecimiento de logs, cachés y artefactos de diagnóstico;
3. retirar código legacy solo cuando la cobertura y compatibilidad permitan hacerlo;
4. conservar separados los scripts productivos, de diagnóstico y de mantenimiento.
