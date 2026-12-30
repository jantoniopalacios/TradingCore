# Arquitectura de TradingCore

## SCHED-03.D - Correo manual y automático basado en Seguimiento de activos (desplegado en TradingCorePro)

- `history_queries.py::latest_position_events` centraliza la consulta existente de la última compra/venta (máximo ID de diario por resultado; COMPRA/VENTA/BUY/SELL, excluye ACT_SL). La vista SQL conserva esta semántica y el correo usa la misma consulta.
- `history_email.py::load_tracking_rows` recupera únicamente los IDs devueltos por save_backtest_batch del propietario autorizado, omite la columna grafico_html y exige la tanda completa y única. Proyecta con stored_params/stored_execution_state, asset_summary y project_history_row; no recalcula datos, no amplía la ventana ni escribe históricos. Consulta después del guardado confirmado y de la retención existente; si ya no está completa, no envía un informe incompleto.
- `render_tracking_report` selecciona las diez columnas no interactivas de HISTORY_VIEWS["tracking"] usando HISTORY_COLUMN_BY_KEY, en el orden de la vista y filas por símbolo. Presentación HTML con escape de valores y estilos en línea equivalentes a Seguimiento (formatos a dos decimales, signos, colores/direcciones, unidades, pendientes, SL individual y N/D); alternativa de texto con los mismos valores. Formateador de correo separado del template web por compatibilidad con clientes de correo; mantener equivalencia al evolucionar el catálogo o el formato. No incorpora controles, enlaces de gráficos ni ajustes visuales de sesión.
- La primera entrega (`87c4089`) distinguía formato manual y automático mediante scheduled_report. Ampliación aprobada el 30/12/2026: `Backtest.py::ejecutar_backtest` usa una única ruta HTML/texto para ambos, después de guardar SQL. Se elimina scheduled_report y el cuerpo antiguo de tres columnas. El Scheduler conserva las opciones del corte diario; la ejecución manual mantiene sus fechas. Solo se consulta/crea el informe si enviar_mail está activo y destinatario no vacío; los espacios externos se eliminan. La activación del Scheduler no condiciona el correo manual. Cabecera y avisos preexistentes conservados; un fallo al preparar o enviar mantiene SQL y mail_status=error (parcial para Scheduler), sin modificar estado de finalización manual ni añadir aviso al panel.
- `utils_mail.send_email(..., html_body=None)` conserva la estructura anterior si no hay HTML. Con HTML compone multipart/alternative (texto UTF-8 y HTML UTF-8), compatible con adjuntos en el contenedor existente. No cambia TLS, autenticación, aceptación integral SMTP, timeout o ausencia de reintentos.
- ENVY: entrega inicial 67 pruebas específicas y 800 passed/29 warnings/41 subtests; vista previa real de seis activos de europa con coincidencia confirmada por el responsable. Ampliación: 77 pruebas específicas y 810 passed/39 warnings/41 subtests, casos manuales y automáticos con SMTP simulado. Renderizador sin cambios. Despliegue conjunto autorizado en TradingCorePro `5a844c7` el 30/12/2026; regresión 809 passed, 1 skipped, 39 warnings, 41 subtests, servicios Running y HTTP 200. Prueba real manual de europa con Scheduler/retención desactivados y correo autorizado: recepción HTML y coincidencia con Seguimiento confirmadas por el responsable. Pendiente primera recepción real del cron de juan con el nuevo HTML, prevista 31/12 a las 20:00; verificar asimismo estado, vela, instantáneas SQL y retención. Sin cambios de arquitectura adicionales.

## HIST-02.4.2 - Contraste técnico en la regeneración de gráficos (validado en ENVY y TradingCorePro)

- `routes/graph_data.py::_run_graph_backtest` devuelve la instantánea técnica específica del símbolo de results.attrs['history_indicators'] junto con Backtest, métricas, diario y estado final. `_graph_indicator_comparison` reutiliza el lector stored_history_indicators para ambas instantáneas y acredita fechas frente a sus estados finales y periodos frente a la configuración histórica; fechas o periodos no comparables impiden el contraste.
- Compara los cinco valores originales en % o pp, tolerancia absoluta 1e-8 y relativa 0. Las dos variaciones deben conservar también su signo sin redondear. Ausencia/no finitud no cuenta como coincidencia ni se convierte en cero; status match/different/unverifiable, número de pares comparados y listas independientes de diferencias/ausencias, con precedencia de discrepancia acreditada sobre ausencia parcial.
- `routes/main_bp.py` amplía el aviso existente de origen con el contraste técnico independiente del económico/diario/estado. La regeneración mantiene configuración y fechas históricas, con OHLCV actualmente disponible (caché o descarga según política); no extiende el periodo ni persiste nuevos resultados. Se mantiene el fallback de gráfico antiguo no verificado. La coincidencia de valores finales no certifica identidad de todas las series ni del gráfico original. Sin modificaciones de motor, fórmulas, renderizador, permisos, esquema o persistencia SQL.
- ENVY: 787 passed, 25 warnings, 41 subtests; 6/6 activos de tanda 3 de europa con 5/5 valores técnicos coincidentes, y gráfico anterior sin instantánea SQL correctamente identificado como no verificable 0/5. HIST-02.4.3/4 validados posteriormente en ENVY: manual tanda 4 y Scheduler puntual tanda 5, seis activos acreditados, Momentum activo 14/9; contraste 5/5 por activo en tanda 5 y validación de vistas/detalle/admin, incluyendo MOM cero y N/D histórico. Regresión conjunta con horario 20:00: 790 passed, 25 warnings, 41 subtests. Desplegado en TradingCorePro (31d508b): 789 passed, 1 skipped, 25 warnings, 41 subtests; tanda 65 anterior conserva detalle, valores originales, 0 cerradas, PF/Win Rate y técnicos N/D, gráfico 0/5 no verificable. Validación operativa definitiva 30/12/2026: tandas automáticas 66 y 67 de juan, 8/8 activos con instantáneas válidas, 40/40 valores técnicos disponibles aun con Momentum desactivado, fechas/periodos y métricas acreditados; ambas vistas y 4/4 gráficos de tanda 67 validados por el responsable, 20/20 valores técnicos coincidentes, además de métricas, diario y estado final. Conservación de gráfico original y actualización explícita hasta la última cotización quedan documentadas como opciones futuras, no implementadas; WARM-01 independiente.

## HIST-02.4.1 - Contraste gráfico y calentamiento (diagnóstico; sin cambios funcionales)

- `routes/main_bp.py` regenera con configuración histórica y datos actualmente disponibles, después contrasta vía `graph_data._graph_comparison` seis métricas SQL, diario y estado final; si no puede regenerar, advierte que el gráfico antiguo no está verificado. No escribe resultados SQL. El runner ya devuelve la instantánea técnica regenerada en results.attrs['history_indicators'], pero `_run_graph_backtest` no la transporta al comparador. HIST-02.4.2 reutilizará este contrato, ampliando el aviso sin recalcular históricos ausentes, alterar el renderizador ni introducir nuevas escrituras.
- `Data_download.py` recorta por start_dt/end_dt sin precalentamiento previo, pese al comentario que indica warm-up. Los indicadores y el gráfico nativo utilizan ese mismo intervalo. Con MOM 14/EMA 9, los primeros índices válidos son 14 y 22 (comprobados con datos sintéticos); precalentar cambia medias recursivas. WARM-01 queda como desarrollo independiente prioritario: separar datos de cálculo previos, ventana operativa y métricas/B&H, evitar anticipación y preservar los históricos sin calentamiento; no se incluye en el contraste .2 ni se ha implementado.

## HIST-02.3.C - Ordenación múltiple del historial (validado en ENVY)

- `scenarios/BacktestWeb/static/js/history_sort.js`: comparador sin dependencias, `normalize` limita criterios a columnas visibles y ordenables, elimina duplicados y valida sentido; `advance` incorpora/alterna/desactiva criterios; `compareValues` utiliza valores brutos y fechas ISO, N/D siempre al final, cero válido; `compareRows` aplica criterios sucesivos solo en empate y desempata por símbolo/ID. Pruebas independientes `tests/js/test_history_sort.js` (6 superadas con Node.js en ChatGPT; Node.js no es dependencia de BacktestWeb).
- `_tab_historial.html`: `historyViewSorts` en memoria por vista, `currentHistorySort` y `applyHistorySort` normalizan usando metadatos de catálogo (`data-sort-kind`) y selección de columnas. Ordenación global de las filas de cada tanda, sin cambiar encabezado/resumen ni datos; cabeceras indican sentido/prioridad, aria-sort solo en criterio principal. Clic en columna no activa sustituye por ascendente; Mayús+clic incorpora al final; clic sobre activa alterna ascendente/descendente/desactivada. Sin criterios, símbolo ascendente implícito.
- Diálogo Ordenación edita un borrador separado, con prioridad, sentido, Añadir/Quitar, restaurar, cancelar y aplicar. No hay campos name ni cambios de configuración ejecutable. Visibilidad elimina únicamente criterios de columnas ocultas; cambio de vista recupera selección y ordenación independientes. Conserva detalle, gráfico y resumen de toda la tanda. Sin cambios SQL, cálculos, permisos ni Scheduler.
- Validación ENVY: 767 passed, 25 warnings, 26 subtests; nueve comprobaciones funcionales aprobadas en tanda 3. D (filtrado combinado con contador visible/total, resumen fijo) y E (persistencia de columnas y prioridades por usuario/vista) pendientes; no incorporar fundamentales hasta disponer de datos acreditados.

## HIST-02.3.B - Visibilidad y orden de columnas (validado en ENVY)

- `_tab_historial.html` incorpora un diálogo generado desde `history_columns` y `history_views`: opciones agrupadas por categoría, catálogo de claves estables, lista de orden editable, borrador con Aplicar/Cancelar y restauración del orden inicial de la vista. Símbolo fijo en primera posición; Gráfico opcional sin perder acceso desde detalle. Sin nombres de campos que se envíen como configuración de estrategia.
- `historyViewColumns` conserva la selección aplicada por vista exclusivamente en memoria, `normalizeHistoryColumns` descarta claves desconocidas/duplicadas y fija símbolo primero, `applyHistoryColumns` mueve las mismas celdas de cabecera, activos y resumen en todas las tandas. Mantiene valores SQL originales, N/D, dirección, accesos y significado de totales; no recalcula ni escribe resultados. Si se oculta la columna actualmente ordenada se vuelve a símbolo ascendente; en otro caso se conserva la ordenación simple. Cambio de vista reinicia la ordenación por símbolo.
- Validación ENVY: 765 passed, 25 warnings, 26 subtests; personalización, independencia, orden al ocultar, restauración, accesos y cancelación aprobados con datos reales. C (ordenación múltiple), D (filtros) y E (persistencia de preferencias por usuario/vista) pendientes. El agrupamiento admite nuevas categorías sin incorporar fundamentales ni alterar motor/SQL.

## HIST-02.3.A - Catálogo común y vistas del historial (validado en ENVY)

- `scenarios/BacktestWeb/history_columns.py`: catálogo único `HISTORY_COLUMNS` y vistas `HISTORY_VIEWS` (tracking/evaluation), claves estables, tipo, categoría, unidad, fuente, formato, capacidades de ordenación/filtrado y clave de resumen solo para métricas agregables. `project_history_row` proyecta valores brutos de `asset_summary`, _execution_state y último evento; conserva metadatos de fecha/periodos, dirección a partir de variación no redondeada, posiciones y señales pendientes. Reutiliza `final_positions` para distancia SL, no infiere una protección común cuando varias difieren; datos legados o no acreditados diferenciados de cero. No realiza consultas, cálculos técnicos nuevos ni escrituras SQL.
- `main_bp.py` proporciona una proyección por resultado y catálogo/vistas a `_tab_historial.html`. Una única tabla por tanda y una fila por activo, celdas identificadas por `data-history-column`, `data-sort` bruto y `data-direction` para MOM/EMA-MOM. Selector global cambia visibilidad/orden de las mismas celdas incluidas cabecera y resumen, sin duplicar registros. Seguimiento inicial; Evaluación conserva métricas y renombra OPS. a Cerradas. Ordenación simple determinista con N/D al final y desempate por símbolo; cambio de vista restablece orden por símbolo. Resumen fijo sigue representando la tanda completa, se mantienen detalle, gráfico, permisos y exportaciones.
- Validación ENVY: 763 passed, 25 warnings, 26 subtests; dos vistas aprobadas en tanda 3 de europa, cambio de vista, históricos sin indicadores (tanda 2), detalle y gráfico independiente confirmados. Catálogo extensible a nuevas categorías, sin incorporar fundamentales aún. Personalización B, ordenación múltiple C, filtros D y persistencia de preferencias E pendientes; no modificar configuración ejecutable, resultados ni Scheduler.

## HIST-02.2 - Instantánea técnica por activo (validada en ENVY)

- `trading_engine/core/history_indicators.py` define `_history_indicators`, esquema 1, con `as_of` (fecha ISO de la última vela de la serie), `momentum_period`, `momentum_ema_period`, `momentum` y `momentum_ema` en porcentaje, `momentum_change_pp` y `momentum_ema_change_pp` (valor final menos valor de la vela inmediatamente anterior), y `momentum_difference_pp` (MOM - EMA-MOM). Valores originales sin redondear; null para ausencia/no finitud, 0 válido. Close tiene índice temporal ordenado, único y sin fechas ausentes; no se saltan huecos entre las dos últimas velas. El lector valida el esquema completo, tipos, fecha, periodos, finitud y coherencia de la diferencia.
- `Backtest_Runner.py` captura al concluir cada backtest sobre `strategy.data.Close.s` y periodos efectivos (14/9 predeterminados), usando `momentum_roc`/`momentum_ema` igual que el gráfico, independientemente de momentum_active. No registra indicadores con Strategy.I ni altera warm-up, señales o diario. Una serie no acreditable por error de validación se omite con aviso y no invalida el resultado económico. Transporta instantáneas por símbolo en `DataFrame.attrs['history_indicators']`.
- `Backtest.py` transmite cada instantánea a DBStore con parámetros, métricas, diario y estado final. DBStore excluye valores inyectados por configuración, valida la instantánea suministrada y su fecha frente a _execution_state, guarda los periodos efectivos en parámetros históricos y la serializa en params_tecnicos en la misma transacción atómica; un contrato inválido revierte el guardado. Se preservan _execution_state y _history_metrics, esquema SQL y políticas de conservación, sin duplicar cierre, fecha operativa, posiciones o SL. Manual y Scheduler comparten este camino.
- `history_summary.asset_summary` recupera la instantánea solo si es válida y está alineada con la fecha final y periodos persistidos; si falta o difiere queda no disponible. Exclusión de la clave en formularios, carga de configuraciones, recuperación de parámetros del historial, configuración de regeneración y CSV global. No se recalculan tandas antiguas al leerlas. El panel del gráfico sigue calculando las series de los datos utilizados en la regeneración; la comparación explícita de indicadores originales vs regenerados queda para HIST-02.4. No confundir última vela de la serie utilizada con última operación o señal.
- ENVY: 754 passed, 25 warnings, 26 subtests. Tanda 3 de europa: seis instantáneas nuevas válidas con Momentum desactivado, fechas coincidentes 24/12/2026, 14/9, métricas conservadas; SAN.MC coincide con el gráfico según comprobación del responsable. Ver handoff. La interfaz de las dos vistas y la validación completa de gráficos/Scheduler real son incrementos posteriores; sin despliegue.

## SCHED-03.A - Resultado del transporte SMTP

- `trading_engine/utils/utils_mail.py`: transporte Gmail SMTP STARTTLS con verificación de certificado; timeout 20 s por operación. Retorna True exclusivamente ante aceptación SMTP de todos los destinatarios. Falta de credenciales/destinatario, rechazo parcial o completo y errores devuelven False; un fallo de QUIT posterior no invalida la aceptación. No confirma entrega en buzón y no reintenta automáticamente.
- `Backtest.py`: tras la persistencia SQL de la tanda, conserva el informe de texto y solo registra éxito si send_email devuelve True. Expone mail_status en attrs del resultado; errores de correo no invalidan la tanda. No registra credenciales ni texto de errores SMTP.
- `backtest_scheduler.py`: mail_status separado en estado JSON (not_requested, pending, sent, error, not_sent). Un ciclo con resultados guardados pero correo solicitado no confirmado se registra partial junto con las incidencias de activos, sin repetir el backtest ni correo automáticamente; sin resultados permanece error. No cambia esquema SQL ni consentimientos.
- Validación ENVY: 740 passed, 22 warnings; transporte e integración simulados. TradingCorePro: 739 passed, 1 skipped, 22 warnings; SMTP real validado con cuenta dedicada, TLS, autenticación, aceptación y recepción de un correo de prueba. Recepción del primer informe automático de juan confirmada el 28/12/2026: aceptación SMTP para un destinatario en log y recepción en otro equipo; incidencia de sincronización Outlook ENVY, sin reenvío. Ver handoff.


## SCHED - Conservación de configuración EMA en la ejecución automática

- La configuración EMA v2/v3 se recibe como campos escalares, pero `configurar_clase_estrategia` agrupa condiciones de compra/venta en diccionarios de System. `extract_system_parameters` excluye deliberadamente objetos y diccionarios del motor; la segunda asignación del backtest perdía esas condiciones al trabajar sobre los parámetros devueltos.
- `asignar_parametros_a_system` conserva los campos escalares ema_v2_/ema_v3_ de la versión efectiva desde la configuración de entrada. Así se preservan condiciones, roles, valores y controles temporales en la segunda asignación y el snapshot SQL. Se mantiene la exclusión de objetos internos, los parámetros legados y las prioridades de configuración web. Sin cambio de estrategia ni de esquema SQL.
- Verificación ENVY: pruebas específicas y 729 passed, 20 warnings. Piloto real 1d en modo puntual validado el 25/12/2026 con tres activos y corte 24/12/2026; ver PROJECT_HANDOFF.md. El disparo por horario continuo y los intervalos no diarios quedan pendientes.

## SCHED — Contrato operativo mínimo diario (ENVY, pruebas automatizadas)

- `scheduler_preferences.py`: corte 1d L-V 20:00 Europe/Madrid (desde el ajuste del 28/12/2026; antes 23:00) compartido con trigger de APScheduler y etiqueta web. Modo inmediato antes de corte y fin de semana usa último corte L-V; festivos y disponibilidad se resuelven conservadoramente por ausencia de la vela esperada, no por calendario universal. El ajuste modifica DAILY_SCHEDULER_HOUR sin alterar el contrato de datos; la etiqueta web comparte la constante. ENVY: modo --ahora a las 20:02 del 28/12/2026, seis velas objetivo acreditadas, seis resultados con instantáneas técnicas válidas, estado ok; no acredita disparo cron continuo ni disponibilidad universal. TradingCorePro: piloto original de cron 23:00 validado (28/12, 4 resultados, vela objetivo, retención, correo recibido); versión 31d508b reiniciada con cron 20:00; horario habitual validado en producción con tandas 66 (29/12) y 67 (30/12), cuatro velas objetivo e instantáneas técnicas por sesión, recepción de correo del 29 y estado ok/SMTP aceptado del 30. Retención consentida de cinco y tres tandas existentes tras borrado manual confirmado. Horarios por usuario quedan como evolución futura no implementada.
- `ejecutar_backtest(..., daily_close_cutoff=...)`: argumento operativo explícito, solo para el Scheduler 1d. Sustituye fin efectivo (`end_date` y `END_DATE`) sin cambiar la configuración de usuario. `descargar_datos_YF(..., daily_close_cutoff=...)` comprueba vela objetivo OHLCV, fecha y mtime de la caché posterior al corte; actualiza si no cumple. Acepta nueva vela de igual cobertura sin perder fechas antiguas; conserva caché y excluye activos no acreditados. No modifica ruta manual ni garantiza cierre universal por mercado. Logs/diagnósticos informan incidencias; ejecución vacía es error y resultados con omisiones son parciales, sin nueva tabla SQL.
- `scripts/scheduler/process_lock.py`: descriptor exclusivo del SO sobre `logs/backtest_scheduler.lock` por instalación, continuo y --ahora. Liberación automática por cierre del descriptor/terminación; el fichero no se borra y su existencia no significa actividad. PID es informativo. `--estado` no escribe JSON/PID; --ahora conserva historial de ejecuciones y registra su propio ciclo. La ruta admin de inicio no solapa modos; parada HTTP devuelve 409 y se administra desde Windows. Se mantiene la transacción SQL y retención común; no bloquea BacktestWeb globalmente, por lo que el piloto evita escrituras simultáneas.
- Validación automatizada en ENVY: 727 passed, 20 warnings; ejecución real diaria, semanal/mensual y transporte SMTP pendientes. Ver PROJECT_HANDOFF.md.



## HIST-01 — Instantánea de métricas (validada en ENVY y TradingCorePro)

- `trading_engine/core/history_metrics.py`: proyección de estadísticas nativas por símbolo antes del resumen redondeado. Contrato `_history_metrics` esquema 1, fuente `backtesting.py`, objeto `metrics`; sufijos `_pct` en porcentaje (5 representa 5 %), ratios adimensionales, `avg_trade_duration_seconds` en segundos de duración nativa. Valores no finitos o ausentes son null, no cero.
- Incluye Return, Buy & Hold, Return anualizada, drawdown, Sharpe, Sortino, Calmar, Profit Factor, Win Rate, Expectancy, mejor/peor/media de trade y exposición nativa (según biblioteca; no implica incluir todas las posiciones abiertas). Patrimonio y PnL latente bruto siguen en `_execution_state`; PnL y comisión de cierres en diario confirmado. No duplicar contabilidad ni descontar comisiones dos veces.
- El runner conserva el resumen legado y transporta el snapshot por símbolo en `DataFrame.attrs['history_metrics']`. BacktestWeb lo pasa a DBStore dentro de la misma transacción de tanda; se guarda en `params_tecnicos` sin migrar SQL. Sortino y Expectancy (%) también se rellenan en columnas existentes. El snapshot no es configuración ejecutable, se excluye de formularios, importación de configuración, regeneración y CSV global.
- No reconstruir históricos: ausencia del snapshot significa no disponible. Las columnas antiguas mantienen sus convenciones hasta rediseñar los consumidores; el nuevo resumen deberá preferir las métricas acreditadas. Sin cambios en señales ni ejecución nativa.

## HIST-01 — Resumen por tanda y activo (validado y desplegado)

- `history_summary.py` proyecta métricas acreditadas con preferencia al snapshot nativo; fallback SQL mínimo sin reconstrucción. Medias de rentabilidad y B&H sólo con cobertura completa; diferencia en puntos porcentuales. Suma de operaciones y Win Rate ponderado por número de cierres si los datos están acreditados. No agregar Sharpe, Drawdown ni Profit Factor como cartera.
- `_tab_historial.html`: tandas compactas, listado ordenable de activos con cabecera y resumen inferior fijos durante scroll interno, última compra/venta (no ACT_SL), gráficos en pestañas independientes. PnL sigue siendo simulado. Los ajustes de formato no modifican datos SQL: modelo común en cabecera, fechas de medianoche no intradiarias simplificadas, SL con 2 decimales (solo presentación) y valor original en tooltip; columna de último cambio alineada a la derecha y separada de Win Rate.
- Se conserva la recuperación conjunta de activos y la API Get Trades anterior; el listado abre el modal de detalle descrito a continuación. Presentación, resumen fijo y ordenación ascendente/descendente aprobados por el usuario (tanda 9, 22/12/2026).

## HIST-01 — Detalle por resultado (validado y desplegado)

- `history_detail.py` proyecta métricas, cierres acreditados, posición final y diario sin persistir ni reconstruir datos. Los fragmentos HTML de `/history_detail/<id>` y `/history_detail/<id>/<view>` se restringen al propietario o admin y excluyen el HTML de gráfico histórico. El resumen consulta solo ventas cuando hay estado acreditado; Operaciones y Diario se consultan al activar su pestaña. `get_strategy_params` aplica el mismo permiso.
- Agrupación por resultado y trade_tag; una compra y una venta confirmadas o una posición abierta acreditada en la instantánea, con cantidades concordantes. Los ACT_SL quedan asociados al tag y no cuentan como operaciones. Eventos ambiguos o antiguos sin acreditación permanecen íntegros en Diario, sin emparejamiento inferido. Se muestra PnL de venta neto y comisión total de cierres sin volver a restarla. PnL latente es bruto; distancia a SL en porcentaje del último cierre. No inventar capital o equity faltantes.
- Modal con Resumen, Operaciones, Posición final, Diario (filtro de ACT_SL) y Configuración; parámetros escalares y contexto renderizados con escape, recuperación de configuración existente y gráfico en otra pestaña. Peticiones canceladas al cerrar el modal; no se modifican datos, CSV, retención ni motor. Ajustes de presentación validados: Último SL en operaciones (venta/último ACT_SL/entrada para cerradas y stop de instantánea para abiertas), contexto en filas independientes sin alterar disposición de columnas, JSON completo opcional, formatos de número y duración sin modificar datos. Retorno explícito desde configuración por categorías a la pestaña Configuración del mismo resultado. Validación funcional en ENVY: AENA.MC (cerradas y abierta), ACS.MC (sin operaciones) y ACX.MC (solo cerradas), filtros Diario, retorno desde categorías, gráfico independiente y ordenación del listado. Despliegue en TradingCorePro concluido con `d106f3b` (22/12/2026). Históricos anteriores consultados y nuevo resultado 92410 de AENA.MC, tanda 62, con instantáneas válidas, una operación abierta y 113 ACT_SL correctamente agrupados. Ver PROJECT_HANDOFF.md.

## MOM-01 — Indicador Momentum (14/12/2026)

`trading_engine/indicators/Filtro_Momentum.py` contiene ROC = 100 × (Close[t] / Close[t-n] − 1) y EMA del ROC con `adjust=False`, `min_periods=m`, reinicio tras valores no finitos. Precios no positivos o no finitos no son utilizables. Periodos enteros positivos, valores iniciales 14/9. Las condiciones utilizan exclusivamente observaciones disponibles; extremos estrictos de tres velas confirmados en la tercera.

`estrategia_system.py` calcula las series cuando Momentum está activo sin registrarlas en `self.I()` para no prolongar el calentamiento automático; la lógica consume el prefijo disponible en cada decisión. `Logica_Trading.py` combina señales internas OR y filtros internos AND, después de los cuales las señales de indicadores se combinan OR. Los filtros globales de compra son AND e incluyen la vía B&H ordinaria; la posición inicial excepcional conserva su precedencia. Una señal de compra MOM habilitada desplaza el respaldo B&H por sí misma; solo filtros o ventas no lo hacen. Se conserva la prioridad de las salidas existentes y el stop nativo. Sin calentamiento previo WARM-01.

`configuracion.py`, `routes/config_helpers.py`, `routes/helpers.py` y `_tab_momentum.html` integran parámetros escalares, roles y restauración con valores predeterminados desactivados para configuraciones anteriores. Persistencia JSON existente, sin migración SQL. `graph_render.py` incorpora MOM y EMA-MOM con nivel cero y rango horizontal nativo compartido, también cuando existe Equity; la regeneración sigue sin escribir resultados SQL.

`momentum_export.py` reutiliza cálculos por símbolo, intervalo, rango y periodos durante cada descarga. Lee OHLCV local, sin proveedores ni persistencia. Prioriza contexto original con fecha de referencia salvo ventas por stop (el contexto de protección puede ser anterior). Reconstruye con etiqueta exacta de señal cuando consta; en ausencia de esta, solo diario con vela estrictamente anterior al día operativo. Referencias ambiguas o datos insuficientes quedan NO_DISPONIBLE; se admite cobertura parcial de campos numéricos durante el arranque. No se amplía reconstrucción de históricos antiguos por decisión funcional. Las dos exportaciones añaden nueve campos MOM al final; la global también incluye parámetros dinámicos. No equivalen a instantánea histórica garantizada.

Validación ENVY: 654 pruebas, tandas diarias y semanales; mensual/intradiaria y Scheduler real no comprobados. Integración funcional concluida, consolidación pendiente.


## Regeneración gráfica histórica - INC-GRAF-01 (08/12/2026)

Implementado y consolidado en desarrollo: `264f1b5` (base `50589b4`).
`routes/config_helpers.py` recupera configuración histórica; `configuracion.py`
permite configurar una clase de estrategia independiente. `graph_data.py`
reutiliza el runner y el cálculo fundamental sobre EPS local cuando procede,
sin actualizar proveedores fundamentales ni persistir valoración nueva.
`main_bp.py` contrasta métricas, diario y estado final, distingue recálculo
coincidente, discrepancias y gráfico antiguo, y personaliza el título HTML.
La ausencia histórica del metadato native_stop_enabled no invalida por sí sola
un modelo MOTOR-01 acreditado; el runner determina su activación efectiva.

`graph_render.py` conserva el GridPlot nativo, libera su documento Bokeh,
incorpora capas y serializa con file_html. Eje por índice de vela, sin
remuestreo en esta ruta; Equity adicional con rango compartido cuando no hay
trades cerrados. EMA sobre precio; Compra y Venta representan ejecuciones
simuladas, no órdenes reales. Señales pendientes quedan en el estado interno.
El diario conserva nivel y vigencia de protecciones para dibujar tramos
escalonados por tag, sin prolongarlos tras el cierre de la posición.
No se altera la lógica económica ni se fuerza finalize_trades.

Backtest y DBStore dejan de persistir nuevos HTML/snapshots gráficos; consultar
historial no escribe resultados ni trades. Se conservan gráficos antiguos con
advertencia si no se acredita el modelo. Retención autorizada al ejecutar
nuevas tandas sigue independiente de la consulta. Sin garantía de identidad
de datos históricos ni de rendimiento en series intradiarias extensas.

## Motor de ejecución vigente en desarrollo (08/12/2026)

Referencia de código consolidado: `b3b6b34`, versión de modelo
`motor01_native_v1`. La arquitectura objetivo inferior sigue vigente para
CARTERA; esta sección describe lo implementado en MOTOR-01, no producción.

- `trading_engine/core/execution_model.py`: contrato de modelos y versión;
  `close_open` por defecto y `close_close` comparativo. Ambos con
  `finalize_trades=False`; señales de mercado de la vela final pueden quedar
  pendientes. No equivale al modelo legacy con liquidación artificial.
- `execution_journal.py`, `Logica_Trading.py` y `System` en
  `scenarios/BacktestWeb/estrategia_system.py`: asociación por tag de
  solicitud, ejecución confirmada y contexto técnico. Operaciones nativas
  abiertas/cerradas son fuente económica; eventos ACT_SL no son trades.
  Registrar motivo y nivel de stop vigente aunque el motor pierda SL tras gap.
- `Backtest_Runner.py`: activa la protección nativa para System, consolida
  historial y estado final por símbolo, expone modelo y versión. Bróker
  procesa vela antes de estrategia; nuevo stop calculado al cierre no se
  aplica retroactivamente. Stop inicial con orden de entrada; Low <= stop
  activa salida de posición larga; gaps estimados por motor. Las variantes
  de cálculo base, break-even, swing y RSI permanecen diferenciadas.
- Estado final con esquema 1: alcance simulated/per_symbol, fecha de corte,
  último cierre, patrimonio, capital, comisión, número de trades cerrados,
  posiciones abiertas (tag, entrada, cantidad, stop, valor a mercado y PnL
  bruto no realizado) y señales pendientes. Patrimonio incluye costes ya
  incurridos, no una liquidación hipotética. No es contabilidad de cartera real.
- BacktestWeb: selector, configuración tipada, DBStore y
  `execution_metadata.py` preservan modelo/versionado y estado en JSON de
  configuración existente (`_execution_state`), sin nueva tabla/migración.
  Contexto de ejecución guarda tamaño y comisión total de cierre; fecha de
  señal diferenciada de ejecución. El stop nativo efectivo se persiste desde
  el runner. Históricos sin modelo acreditado permanecen identificados como
  tales. Exportación JSON complementaria; CSV individual mantiene columnas.
- Scheduler consume la configuración tipada y el motor compartido; pruebas
  de integración con dependencias sustituidas. Informes de simulación, no
  confirmación de operaciones reales. Ejecución programada real pendiente.
- INC-GRAF-01 pendiente: regeneración bajo demanda desde configuración
  histórica, sin escrituras SQL ni HTML persistido. Conservar herramientas
  nativas, curva de patrimonio y posiciones abiertas; representar stop
  escalonado vigente, no interpolado, con fecha de cálculo/vigencia y motivo,
  vinculado a tag. Señales pendientes distintas de ejecuciones. No reactivar
  finalización artificial para dibujar trades. Contrastar gráfico recalculado
  con historial y advertir diferencias de datos/versión; diseño aún pendiente.

## Principios transversales y arquitectura objetivo (07/12/2026)

Diseño aprobado como dirección futura, no descripción del código instalado.
Los contratos existentes inferiores siguen vigentes hasta su modificación
validada. Consultar el handoff para el estado y la evidencia experimental.

- Modularidad, simplicidad, fuente única de verdad por dominio,
  reutilización, trazabilidad, reproducibilidad y causalidad temporal.
  Diseñar interfaces que permitan evolución sin implementar componentes
  especulativos. No duplicar cálculos ni acoplar dominio a Flask, SQL o
  detalles privados de la biblioteca de ejecución sin necesidad justificada.
- Datos de mercado y fundamentales compartidos; lógica de valoración,
  indicadores, señales y cálculo de protección reutilizable por selección,
  simulación y seguimiento de cartera real. Separar información disponible
  en la fecha de decisión de datos revisados o publicados posteriormente.
- Contrato de simulación objetivo: señal, solicitud de orden, ejecución
  confirmada y evento de gestión son conceptos distintos. Identificadores
  y contexto técnico asociables; fecha/precio de decisión distintos de
  fecha/precio de ejecución. El motor nativo es fuente económica de la
  simulación; el historial consolidado no constituye una segunda contabilidad.
- Close/Open principal y Close/Close comparativo, identificados por modelo
  y versión. Stop nativo vigente intravela; cálculo de nuevos niveles a
  vela cerrada. Registrar el motivo y nivel de protección aun si el SL
  nativo resulta None tras un gap. No utilizar información futura.
- Posiciones abiertas valoradas a mercado sin liquidación artificial en
  modelo operativo. Diferenciar posiciones, órdenes pendientes, PnL
  realizado/no realizado y métricas calculadas sobre operaciones cerradas.
- Cartera simulada y cartera real son dominios distintos. En la primera,
  ejecuciones nativas; en la segunda, movimientos reales confirmados por
  el usuario (o futura importación conciliada). Una señal no acredita una
  ejecución real. Reutilizar contexto sin mezclar contabilidades.
- Evolución a cartera multiactivo: selección/ranking causal del universo,
  señales por activo, asignación de capital compartido, límites de riesgo
  y priorización. No presuponer soporte de cartera de backtesting.py;
  evaluar motor/orquestación cuando se aborde esa línea.
- Scheduler y consumidores web/SQL/CSV/informes deben utilizar contratos
  coherentes y distinguir simulación, señales pendientes y hechos reales.
  Correo tras vela cerrada; no confundir stop alcanzado según OHLC con
  confirmación de ejecución del bróker real. No activar automatización ahora.

Flujo objetivo: datos -> lógica fundamental/técnica -> universo y señales
-> simulación o seguimiento real -> evaluación y alertas. La cartera real
recibe movimientos confirmados independientemente de las señales.

Criterios de aceptación transversales: requisitos actuales, regresión,
funcionalidades existentes, ausencia de duplicación injustificada,
causalidad, trazabilidad, reutilización y compatibilidad razonable con
CARTERA. Registrar decisiones y límites en documentación; no introducir
esquemas, servicios ni interfaces futuras sin una necesidad demostrada.

## Reconstruccion fundamental de operaciones (FUND-01A.2 y FUND-01A.3)

Modulo:
`trading_engine/fundamentals/trade_enrichment.py`.

La clase `TradeEnricher` constituye un componente auxiliar
de reconstruccion fundamental para exportaciones.

### Responsabilidades y dependencias

- Lectura de fundamentales normalizados en
  `Data_Files/Fundamentals`.
- Lectura de historicos diarios en `Data_Files`.
- Validacion de simbolos, estructuras, valores y fechas.
- Seleccion temporal conservadora de EPS y precios.
- Calculo de las ocho metricas fundamentales del contrato.
- Modo completo: ocho metricas y quince campos de trazabilidad.
- Modo exportacion: ocho metricas y siete campos de trazabilidad.
- Gestion de datos ausentes, conflictos y errores de fuente.
- Reutilizacion de fuentes y resultados en la instancia.

### Aislamiento

- Sin dependencia de Flask ni PostgreSQL.
- Sin consultas a proveedores externos.
- Sin escrituras en las fuentes de datos.
- Sin alteracion de estrategias, motor o resultados.
- Sin dependencia de la activacion del filtro fundamental.
- La integracion web usa una instancia por exportacion,
  evitando compartir resultados entre peticiones o usuarios.

### Contrato temporal

Las publicaciones y precios de referencia deben ser
anteriores al dia operativo registrado.

Los precios trimestrales utilizados para PER M5Y corresponden
al cierre fiscal o a una sesion anterior. Todos los EPS
dependientes deben superar el corte temporal operativo.

Se aplican controles de continuidad trimestral de 70-110 dias
y antiguedad maxima de precios de siete dias naturales.

Los valores reconstruidos no representan necesariamente
las versiones historicas originales conocidas por el mercado.
Las limitaciones se conservan en observaciones y, en modo detallado,
en el contexto JSON.

### Estado de integracion

Modulo e integracion validados en ENVY: 75 pruebas especificas y
500 generales (03/12/2026), con validaciones reales de ambos CSV.

### Integracion web y contrato de exportacion (FUND-01A.3)

`scenarios/BacktestWeb/routes/main_bp.py` integra `TradeEnricher`
en `export_tanda()` y `export_todo_admin()`, con las rutas existentes
`/export_tanda/<int:tanda_id>` y `/export_todo_admin`.
`_new_trade_enricher()` crea una instancia por descarga con las rutas
configuradas mediante `DATA_FILES_BASE_PATH` y `detailed=False`.
`_trade_enrichment_values()` respeta el orden de `EXPORT_COLUMNS`.

- Modo detallado por defecto: 23 campos; contexto JSON y trazabilidad
  completa disponibles para diagnostico interno.
- Modo exportacion: 15 campos; evita construir el contexto JSON
  detallado, conserva las mismas metricas, advertencias y controles.
- Individual: 11 columnas originales + 15 fundamentales = 26.
  Global: 11 originales + parametros dinamicos ordenados + 15
  fundamentales (297 columnas con 271 parametros en la muestra ENVY).
- Metricas en orden: `EPS_Diluido`, `LTM_EPS`, `LTM_EPS_Pct`, `PER`,
  `PER_M5Y`, `PER_vs_M5Y_Pct`, `MoS`, `Full_Ratio`.
- Trazabilidad exportada en orden: `Fund_Fecha_Publicacion`,
  `Fund_Proveedor`, `Fund_Antiguedad_Dias`, `Fund_Estado`,
  `Fund_Observaciones`, `Fund_Precio_Referencia`, `Fund_Fecha_Precio`.
- Solo en modo detallado: `Fund_Fecha_Referencia`, `Fund_Periodo_Fiscal`,
  `Fund_Origen`, `Fund_Actualizado_UTC`, `Fund_Reconstruido_UTC`,
  `Fund_Proveedores_Calculo`, `Fund_Contexto`, `Fund_Fuente_Precio`.
- Conserva autenticacion, permisos, nombres de descarga, separador
  punto y coma y resultados originales. Individual: `Usuario` es el
  usuario de sesion; el global usa `Usuario Propietario`. La consulta
  individual filtra por propietario y tanda, con acceso ajeno solo admin.
- No se persisten fundamentales reconstruidos ni se modifica el motor.
  Las rutas mantienen la materializacion de resultados y CSV en memoria;
  no se ha introducido streaming ni medido el pico de memoria.

La ayuda contextual y el Manual de Usuario pertenecen a FUND-01A.4.
La validacion integral y el eventual despliegue autorizado siguen pendientes.


Documento canónico de arquitectura funcional y técnica de la aplicación.

Última actualización: 03/12/2026 (integración de exportaciones FUND-01A.3; se conservan las secciones históricas)

## 1. Visión General

TradingCore está organizado en tres capas:

1. `trading_engine/`: motor de trading reutilizable (lógica técnica, ejecución de backtests, utilidades).
2. `scenarios/BacktestWeb/`: escenario web Flask que orquesta configuración, ejecución y persistencia.
3. PostgreSQL: almacenamiento de configuración de usuario, resultados y detalle de trades.

La comunicación es directa por importaciones Python y por base de datos. No se usa cola de mensajes.

## 2. Módulos Principales y Función

### 2.1 Motor (`trading_engine/`)

`trading_engine/core/Logica_Trading.py`
- Coordina la lógica de entrada/salida.
- `check_buy_signal(strategy_self)`: aplica señales OR, filtros AND y ejecuta compra.
- `manage_existing_position(strategy_self)`: gestiona cierres técnicos por indicador y, si no aplica ninguno, el stop dinámico (stop base, break-even, swing stop y trailing por RSI cuando está configurado).

`trading_engine/core/Backtest_Runner.py`
- Ejecuta backtest por símbolo y multi-símbolo sobre `backtesting.py`.
- `run_backtest_for_symbol(...)`: corre una estrategia para un ticker.
- `run_multi_symbol_backtest(...)`: consolida métricas, trades y objetos de backtest.

`trading_engine/indicators/`
- Implementación por indicador/filtro: EMA, RSI, MACD, Stochastic, Bollinger, ATR, MoS, Volume.
- Patrón funcional usado por el motor:
  - `update_*_state(...)`
  - `check_*_buy_signal(...)`
  - `check_*_sell_signal(...)`
  - `apply_*_filter(...)` (cuando aplica)

`trading_engine/utils/`
- Descarga de datos (`Data_download.py`), cálculo de ratios/fundamentales (`Calculos_Financieros.py`), correo (`utils_mail.py`) y utilidades técnicas.

`trading_engine/fundamentals/`
- Capa normalizada de fundamentales, acumulativa por símbolo e integrada con el backtest web mediante un adaptador de compatibilidad.
- `FundamentalRecord` conserva `symbol`, `fiscal_date`, `reported_date`, `metric`, `value`, `provider`, `source_type` y `updated_at`.
- `FundamentalStore` fusiona registros por símbolo sin eliminar la procedencia; `fiscal_date` identifica el trimestre y `reported_date` indica desde cuándo podía conocerse el dato.
- `providers/yahoo.py` y `updater.py` mantienen la actualización operativa de los datos recientes.
- `providers/alpha_vantage.py` y `bootstrap.py` construyen el histórico inicial consultando el endpoint EARNINGS una vez por símbolo. El bootstrap persiste su estado en `<fundamentals_path>/bootstrap_state.json`.
- `FundamentalService` coordina actualización Yahoo y bootstrap, y devuelve cobertura/estado por símbolo.
- `legacy_adapter.py` convierte EPS normalizado al DataFrame legacy-compatible que consume Full Ratio.

Almacenamiento fundamental:

- `Data_Files/Fundamentals/` es la caché normalizada: un CSV por símbolo exacto (por ejemplo, `AAPL.csv`) con columnas `symbol`, `fiscal_date`, `reported_date`, `metric`, `value`, `provider`, `source_type` y `updated_at`; también guarda `bootstrap_state.json`. No debe contener archivos `Q*`.
- `Data_Files/Fundamentals_Legacy/` contiene exclusivamente la caché de compatibilidad/fallback (`Q0_*`, `Q1_*`, etc.). No pertenece al modelo normalizado.

### 2.2 Escenario web (`scenarios/BacktestWeb/`)

`scenarios/BacktestWeb/app.py`
- Factory Flask (`create_app`), configuración de DB y logging.

`scenarios/BacktestWeb/routes/main_bp.py`
- Endpoints web de configuración, lanzamiento de backtest, consulta de resultados y logs.
- `launch_strategy()` lanza ejecución asíncrona en hilo.
- `backtest_status()` devuelve estado en vivo de la ejecución para la UI (fase, mensaje, eventos, estado final).
- El guardado de configuración soporta modo AJAX para persistir sin redirección completa.

`scenarios/BacktestWeb/routes/backtest_status.py`
- Estado en memoria de ejecuciones de backtest por usuario (`queued`, `running`, `completed`, `error`).

`scenarios/BacktestWeb/routes/config_helpers.py`
- Helpers de construcción y normalización de parámetros de configuración desde el formulario web.

`scenarios/BacktestWeb/routes/graph_cache.py`
- Gestión de caché de artefactos de gráficos (snapshots HTML) y limpieza de expirados.

`scenarios/BacktestWeb/routes/graph_render.py`
- Renderizado del gráfico nativo del motor y fallback desde snapshot cuando no está disponible.

`scenarios/BacktestWeb/routes/scheduler_helpers.py`
- Lectura de estado y validación de PID del scheduler.

`scenarios/BacktestWeb/scheduler_preferences.py`
- SCHED-02.A.1: lectura segura de la configuración JSON y criterio compartido de activación por usuario. Solo `true` booleano o texto `true` (sin distinguir mayúsculas y con espacios exteriores permitidos) habilita el Scheduler; ausencia, configuración inválida u otros valores lo dejan desactivado.
- APScheduler y BacktestWeb utilizan este criterio tanto para los jobs previstos como para el modo inmediato y la comprobación previa a la ejecución. El refresco elimina los jobs de usuarios que desactivan la preferencia.
- La ejecución programada no depende de `enviar_mail`: el cálculo se lanza aunque esté desactivado o falte el destinatario. El correo programado requiere su propia activación y un destinatario no vacío; el comportamiento de correo manual se conserva.

`scenarios/BacktestWeb/file_handler.py`
- Lectura/escritura de configuración `.env`, generación del árbol del explorador de ficheros (`get_directory_tree`) y control de acceso a documentación por rol (`is_docs_path_allowed`).

`scenarios/BacktestWeb/Backtest.py`
- `ejecutar_backtest(config_dict, progress_callback=None)`: orquestador operativo con reporte de progreso por fases.
- Carga configuración, obtiene símbolos, descarga datos, ejecuta motor, genera gráficos y persiste resultados.

`scenarios/BacktestWeb/estrategia_system.py`
- Clase `System(Strategy)` como adaptador entre `backtesting.py` y motor.
- `init()`: inicializa indicadores y estados.
- `next()`: delega en wrappers que llaman a `check_buy_signal` y `manage_existing_position`.

`scenarios/BacktestWeb/database.py`
- Modelos SQLAlchemy: `Usuario`, `ResultadoBacktest`, `Trade`, `Simbolo`.

`scenarios/BacktestWeb/DBStore.py`
- Persistencia transaccional de resultados y trades (`save_backtest_run`).

## 3. Fases de ejecución (orquestador)

`ejecutar_backtest()` reporta el progreso en 11 fases mediante `progress_callback`:

```
[1/11] Configuracion
[2/11] System
[3/11] Base de datos
[4/11] Datos de mercado
[5/11] Fundamentales (opcional)
[6/11] Filtros
[7/11] Motor
[8/11] Graficos
[9/11] Persistencia SQL
[10/11] Cierre
[11/11] Notificacion
```

## 4. Contratos entre módulos

Contrato de decisión en cada vela:

1. `System.next()`
2. Si hay posición: `manage_existing_position(self)`
3. Si no hay posición: `check_buy_signal(self)`

Contrato de indicadores:

- `update_*_state()` actualiza flags `*_STATE`.
- `check_*_buy_signal()` y `check_*_sell_signal()` retornan señal + motivo.
- `apply_*_filter()` aplica veto/permiso global cuando corresponde.

Contrato de la capa HTTP (`main_bp.py`):

- Expone `GET /backtest_status` para polling de progreso desde la UI.
- Gestiona estado de ejecución en memoria por usuario (`queued`, `running`, `completed`, `error`).
- En guardado de configuración, devuelve JSON cuando el request es AJAX (`X-Requested-With: XMLHttpRequest`).
- El visor web de ficheros restringe lectura a rutas controladas (`logs/`, `docs/`) y evita path traversal fuera de esas raíces.
- `logs/` solo es accesible para el rol admin.
- `docs/` se filtra por rol: el árbol mostrado y la apertura de ficheros usan la misma regla de autorización.
  - Usuario normal: solo puede ver/abrir la documentación funcional permitida.
  - Admin: puede ver/abrir todo `docs/`.
  - La autorización se valida también en backend (`view_file`), no solo ocultando elementos en el árbol de la UI.

## 5. Flujo End-to-End

1. El usuario guarda parámetros en la web.
2. Se persiste configuración en `usuarios.config_actual` (JSON), excepto parámetros operativos no persistentes (por ejemplo `end_date`).
3. `launch_strategy()` prepara `config_web` y abre hilo de ejecución.
4. `launch_strategy()` inicializa estado de ejecución en memoria (run_id/tanda/status inicial).
5. La UI consulta `GET /backtest_status` en polling para mostrar progreso por fases en el modal de lanzamiento.
6. `ejecutar_backtest()` mezcla configuración guardada y enviada, y reporta hitos con callback.
7. Obtiene símbolos del usuario (`simbolos`).
8. Descarga datos de mercado y, si `filtro_fundamental` está activo, envía exactamente los símbolos configurados a la actualización fundamental.
9. La capa normalizada intenta actualizar Yahoo y solicita bootstrap Alpha Vantage solo si existe `ALPHA_VANTAGE_KEY`. Se usa la caché normalizada para los símbolos cubiertos; `manage_fundamental_data(...)` atiende únicamente los símbolos faltantes en `Fundamentals_Legacy/`.
10. Full Ratio calcula y propaga los valores trimestrales desde `reportedDate`; después se aplica la selección fundamental y continúa el backtest.
11. Ejecuta `run_multi_symbol_backtest(...)` con `System`.
12. `System.next()` delega en `Logica_Trading` para decidir compra/venta por vela.
13. Se guardan métricas, trades y gráficos en BD/HTML y se exponen en la UI.
14. Al finalizar, se marca estado `completed` o `error`; el usuario confirma con `OK` y se recarga la vista para ver historial actualizado.

### Fundamentales: actualización, estado y fallback

El flujo mantiene el modelo normalizado como fuente principal y un fallback legacy aislado:

```text
símbolos configurados
  -> Yahoo / FundamentalUpdater
  -> Alpha Vantage / bootstrap histórico cuando procede
  -> FundamentalStore (Data_Files/Fundamentals/, CSV normalizado por símbolo)
  -> legacy_adapter.py y EPS utilizable por símbolo
  -> fallback legacy solo para símbolos faltantes (Data_Files/Fundamentals_Legacy/)
  -> combinación en memoria; ante duplicados símbolo/periodo, prevalece normalizado
  -> Full Ratio y selección fundamental
```

La lista de entrada es exactamente el universo configurado; no se añaden activos. Yahoo mantiene la actualización operativa. Alpha Vantage construye histórico mediante el endpoint EARNINGS, con una llamada por símbolo y clave leída de `ALPHA_VANTAGE_KEY`; si falta la variable, no se solicita bootstrap, Yahoo continúa y la ausencia de clave no es un error.

Yahoo obtiene `fiscal_date` del EPS trimestral y asocia `reported_date` con eventos de resultados posteriores mediante una heurística de ingestión con ventana máxima configurable (120 días por defecto). El origen queda reflejado en `source_type`; no se inventa la fecha de publicación a partir del cierre fiscal.

Los estados persistidos del bootstrap son `pending`, `in_progress`, `completed`, `partial`, `quota_blocked`, `no_data` y `error`: `pending` está pendiente de procesar; `in_progress` indica una petición en curso; `completed` requiere al menos 20 periodos EPS únicos; `partial` indica de 1 a 19; `quota_blocked` indica cuota AV agotada; `no_data` indica que no se obtuvo EPS utilizable; `error` indica un fallo de petición o procesamiento. `completed` y `no_data` se omiten en ejecuciones posteriores; `no_data` solo vuelve a intentarse tras un reset explícito. `partial`, `quota_blocked` y `error` son reintentables. Si se agota la cuota AV, se conserva lo ya almacenado, se persiste el estado y se detiene el resto del lote.

Entre 1 y 19 periodos el estado es `partial`; la cobertura por proveedor y símbolo se conserva para diagnóstico. `load_fundamental_data_with_fallback(...)` calcula los símbolos no cubiertos por EPS normalizado utilizable, consulta el mecanismo legacy solo para ese subconjunto y combina ambos resultados en memoria. Un símbolo ya cubierto no se vuelve a descargar por legacy. Ante un error al preparar el adaptador, no hay símbolos normalizados utilizables y se aplica el fallback al universo solicitado.

El dashboard `/fundamentals` y el detalle `/fundamentals/<symbol>` muestran exclusivamente símbolos configurados por el usuario y datos almacenados. Son vistas de solo lectura: no descargan proveedores ni recalculan ratios. La caché de valoración `FR_diario.csv` es global en `Backtesting/Run_Results/Global/FullRatio/`; cualquier usuario ve las métricas globales de los símbolos que tenga configurados. Los resultados de backtest siguen separados por usuario.

Al inicializar la caché global, si todavía no existe, TradingCore fusiona de forma determinista los `FR_diario.csv` legacy de `Backtesting/Run_Results/<usuario>/FullRatio/`, deduplica por `Symbol` + `Date` y deja intactos los ficheros originales. Un archivo global existente nunca se reemplaza durante la migración.

La columna **Cobertura** mide periodos EPS en la caché normalizada, no disponibilidad de valoración: 0 = `Sin datos`; 1–3 = `Cobertura insuficiente`; 4–19 = `Cobertura parcial`; 20 o más = `Cobertura suficiente`. LTM EPS, PER M5Y y disponibilidad de métricas Full Ratio se muestran por separado. LTM EPS requiere cuatro periodos válidos; PER M5Y requiere 20 PER trimestrales válidos. `No calculado` no implica necesariamente un error.

El resumen muestra registros, periodos EPS, primer y último periodo fiscal, último `reportedDate`, proveedores, cobertura, LTM EPS, PER M5Y, disponibilidad Full Ratio y bootstrap. El detalle muestra el histórico normalizado, el gráfico EPS con sus fechas de disponibilidad y métricas de valoración global solo si ya están guardadas. `Eval.` describe disponibilidad/suficiencia de datos, no calidad del activo; `Mantener` y `Desestimar` son una valoración fundamental general de TradingCore, no órdenes de estrategia. El cálculo del MoS es global, mientras que su uso como filtro AND posterior a una señal técnica y sus parámetros (`margen_seguridad_threshold`, `margen_seguridad_minimo`, `margen_seguridad_ascendente`) son configurables por usuario.

### Métricas y disponibilidad temporal

Para EPS diluido, el cálculo conserva la secuencia trimestral por `fiscalDateEnding`, pero el backtest solo dispone cada resultado desde `reportedDate`, inclusive. Una fecha de publicación ausente o inválida no se reemplaza por la fecha fiscal ni por un desplazamiento estimado.

- `LTM EPS`: suma móvil de cuatro trimestres completos; antes de cuatro, queda NaN.
- `LTM EPS %`: variación porcentual de LTM EPS, sin rellenar NaN de forma implícita.
- `PER`: precio dividido por LTM EPS; EPS no positivo invalida el PER.
- `PER M5Y`: media móvil de 20 observaciones trimestrales válidas de PER; antes de 20 queda NaN.
- `% PER vs PER M5Y`: `100 * (PER - PER_M5Y) / PER_M5Y`; si el baseline PER M5Y es inválido o `<= 0`, el resultado es NaN. Negativo indica PER inferior a su media y positivo, superior.
- `Margen de seguridad`: `LTM EPS % - % PER vs PER M5Y`. Es una métrica propia de TradingCore y no necesariamente el concepto clásico de margen de seguridad.
- `Full Ratio`: `Margen de seguridad / PER`.

En una única fecha global de mercado (no una fecha distinta por símbolo), la selección devuelve `Mantener (Atractivo)` solo cuando LTM EPS %, Margen de seguridad y Full Ratio son positivos (AND). Con métricas requeridas disponibles que no cumplen alguna condición devuelve `Desestimar (No cumple criterios)`; si falta una métrica requerida devuelve `No evaluable (Datos insuficientes)`. Desestimar y no evaluable son resultados distintos.

Notas de UX del formulario:

- Navegar entre sub-pestañas de `Configuracion` no persiste automáticamente en base de datos.
- `Guardar Config` es la acción explícita de persistencia de parámetros (ejecutada por AJAX, sin recarga de página).
- Los cambios no guardados permanecen en memoria del formulario mientras no exista recarga de página.

## 6. Patrón de Decisión de Señales

En cada vela:

1. `Logica_Trading` actualiza estados dinámicos de indicadores (`*_STATE`).
2. Evalúa señales de entrada con lógica OR (EMA/RSI/MACD/Stoch/BB).
3. Aplica filtros globales con lógica AND (EMA global, RSI fuerza, ATR, volumen, MoS).
4. Si cumple, ejecuta compra y registra trazabilidad (`technical_reasons`).
5. Si hay posición, evalúa cierres técnicos OR y luego trailing/stop.

## 7. Modelo de Datos (PostgreSQL)

`usuarios`
- Credenciales y `config_actual` JSON.
- `config_actual` guarda la configuración funcional por usuario y omite campos operativos temporales (como `end_date`).
- SCHED-02.A.1: `scheduler_activo` es una preferencia operativa persistente, desactivada por defecto e independiente del correo; no requiere columna nueva ni migración. El formulario Global la guarda como `'True'`/`'False'` y no se incorpora al motor de estrategia. Los snapshots de fichero no transportan esta preferencia; la carga de fichero y presets conserva el valor persistido y la carga de historial no modifica el interruptor.

`simbolos`
- Universo de activos por usuario.

`resultados_backtest`
- Métricas agregadas por símbolo y tanda.

`trades`
- Registro detallado de operaciones (entrada/salida/PnL).

## 8. Persistencia y trazabilidad

- `end_date`: parámetro operativo no persistente en `config_actual`; se define por defecto como `ayer` y puede sobreescribirse por ejecución.
- Logging estructurado del ciclo completo en `logs/`.
- El estado persistente del bootstrap fundamental se guarda en `<fundamentals_path>/bootstrap_state.json`, separado de los CSV normalizados por símbolo.
- Motivos técnicos consolidados en los registros de trade (`technical_reasons`).
- Estado operativo visible en la UI durante la ejecución (fase actual, mensaje y eventos recientes).
- Estado de pestañas (`activeTabKey` y `activeSubTabKey`) persistido en `localStorage` para mantener contexto visual entre recargas.
- El estado/PID del scheduler en `logs/` (`backtest_scheduler_status.json`, `backtest_scheduler.pid`) es distinto de su log persistente, guardado en `Backtesting/logs/backtest_scheduler.log`.

### Persistencia atomica y conservacion de tandas

- `DBStore.save_backtest_batch()` guarda todos los resultados y trades de una tanda en una unica transaccion SQL. Ante cualquier error se ejecuta rollback y no se publican resultados parciales.
- La tanda se identifica mediante (`usuario_id`, `id_estrategia`). La reserva de `id_estrategia` utiliza `MAX + 1` y `pg_advisory_xact_lock` por usuario en PostgreSQL.
- `historial_retention.py` gestiona la conservacion automatica. Solo se ejecuta tras confirmar la nueva tanda, con consentimiento explicito y limite entre 1 y 10.
- Un error posterior de retencion no revierte la nueva tanda ya confirmada.
- La retencion y la limpieza administrativa eliminan tandas completas, incluidos sus trades, dentro del usuario correspondiente.
- Las tandas se ordenan por su fecha representativa `MAX(fecha_ejecucion)`; el identificador no determina su antiguedad.
- Limitaciones conocidas: `MAX + 1` puede reutilizar identificadores eliminados; los borrados manuales y administrativos no estan completamente serializados con las reservas concurrentes.
### 8.1 EMA versionada y posicion inicial de diagnostico (24/11/2026)

**Contrato de configuracion EMA:**

- `ema_config_version` diferencia tres comportamientos. Version 1 (o ausencia de version explicita): modo clasico heredado, con semantica historica de senales y fallback Buy & Hold; version 2: condiciones EMA activas combinadas mediante AND independiente para compra y venta; version 3: cada una de las 18 condiciones por bloque (compra/venta) dispone de ON/OFF y papel `signal` o `filter`.
- EMA v3 exige al menos una condicion `signal` activa y verdadera (OR), y todas las condiciones `filter` activas verdaderas (AND) **en la misma vela**. Sin senales activas no se genera senal EMA. Las condiciones OFF no intervienen. Compra y venta se configuran por separado.
- Los cruces son eventos puntuales, no estados retenidos. Los extremos locales se identifican cuando una vela posterior al extremo confirma el giro: extremo en t-1, confirmacion en t. La auditoria de causalidad no encontro uso explicito de velas posteriores a la vela de confirmacion en los casos cubiertos.
- Los filtros internos de EMA v3 condicionan **la senal del propio bloque EMA**. No equivalen a los filtros globales: la compra del motor puede combinar por OR senales de EMA y otros indicadores, y despues aplica los filtros globales AND. No interpretar un filtro interno EMA como veto global a todas las senales.
- En EMA v2 y v3 se evita el fallback automatico Buy & Hold; el comportamiento clasico se conserva por compatibilidad. Validar comparativas historicas antes de afirmar equivalencia de resultados entre versiones.

**Rutas de integracion:**

- `trading_engine/indicators/Filtro_EMA.py`: calculo y evaluacion de condiciones EMA, incluidos papeles de senal/filtro para v3.
- `trading_engine/core/Logica_Trading.py`: integra las decisiones EMA en el OR de indicadores, los filtros globales de compra y la gestion de cierres.
- `scenarios/BacktestWeb/estrategia_system.py` y `configuracion.py`: parametros, estado y configuracion de la estrategia.
- `scenarios/BacktestWeb/routes/main_bp.py` y `routes/config_helpers.py`: recepcion, normalizacion y persistencia de configuracion.
- `scenarios/BacktestWeb/templates/_tab_ema.html`: interfaz EMA v3 compacta; seis condiciones principales por lado y doce adicionales bajo opciones avanzadas; parametros temporales plegables. El plegado no elimina condiciones ni modifica su semantica.

**Posicion inicial de diagnostico (funcionalidad transversal al backtest):**

- Se activa en Gestion de activos, plantilla `_tab_symbols.html`, mediante `posicion_inicial_diagnostico`; valor predeterminado `False`. El formulario pasa el parametro por `main_bp.py`, `configuracion.py` y `estrategia_system.py` al motor.
- Con la opcion activa, cada instancia por activo intenta **una sola** compra inicial excepcional al primer `next()` operable, sin exigir senales tecnicas ni filtros globales de compra. Las reglas de salida/proteccion siguen vigentes; una vez cerrada la posicion, las compras siguientes se rigen por la estrategia normal. No recupera activos excluidos antes del motor por problemas de datos/seleccion.
- Se invoca `buy()` en `Logica_Trading.py`. El historial conserva `Tipo=COMPRA` por compatibilidad SQL y el texto `POSICION_INICIAL` en `Descripcion`; no se inventa un tipo SQL nuevo. La fecha/precio anotados en la razon de la operacion pueden representar la vela de decision, **no necesariamente el precio efectivo de ejecucion** de `backtesting.py`; esta diferencia queda pendiente de auditoria.
- Es una simulacion de diagnostico distinta de la estrategia normal. Los resultados con y sin esta opcion **no son directamente comparables** como medida de calidad de las senales.

**Estado verificado y limites (24/11/2026):**

- HP250/TradingCoreOld: 370 pruebas tras incorporar posicion inicial; validacion visual de cinco activos (SAN.MC, SAN, ACS.MC, ACX.MC, ANA.MC). Posteriormente se incorporaron 23 pruebas de causalidad en `tests/unit/test_ema_v3_causality.py`; bateria total: **393 passed**.
- Pruebas y capturas respaldan los escenarios observados, no una demostracion exhaustiva de ausencia de sesgo. Pendientes: auditoria separada de la vela y precio reales de ejecucion; comparativa clasico/v2/v3; casos temporales extremos y comprobacion exhaustiva de no repeticion de entrada inicial.
- BreakEven se define operativamente como proteccion inicial mas exigente que el Stop Loss base, no necesariamente una salida sin perdida; no inferir errores por la etiqueta y el PnL aislados.
- Esta documentacion describe la implementacion observada en HP250, **no autoriza despliegue a TradingCorePro** ni sustituye la verificacion de Git y pruebas de una sesion futura.

## 9. Reglas de Extensión

Para añadir un nuevo indicador o filtro:

1. Crear módulo en `trading_engine/indicators/` con funciones de estado/senal/filtro.
2. Inicializar sus series y atributos en `scenarios/BacktestWeb/estrategia_system.py` (`init`).
3. Integrarlo en `trading_engine/core/Logica_Trading.py` en compra/venta/filtros.
4. Exponer parámetros en formulario web y persistencia (`main_bp.py`, `config_actual`).
5. Verificar trazabilidad en `trades` y estabilidad del flujo de backtest.

## 10. Principios de Diseño

- El motor central concentra la lógica de decisión.
- El escenario web orquesta, no duplica reglas de trading.
- La trazabilidad de decisiones es parte del diseño (logs y razones técnicas).
- La configuración funcional se trata como dato persistente por usuario.
- Parámetros operativos de ejecución puntual pueden ser no persistentes (ejemplo: `end_date` con valor por defecto dinámico `ayer`).



## 11. EMA unificada en la interfaz — contrato vigente desde 02/12/2026

Esta seccion **actualiza** la descripcion historica de tres modos visibles en el apartado 8.1. Las versiones 1/2/3 permanecen documentadas como historial de semanticas del motor, pero el formulario de **nuevos backtests** ya no muestra un selector de version: presenta una unica **EMA** cuya semantica corresponde a `ema_config_version=3`.

- Persistencia/compatibilidad: se mantienen `ema_config_version="3"`, los campos `ema_v3_buy_*`/`ema_v3_sell_*`, sus flags ON/OFF, roles `signal`/`filter` y parametros temporales; no renombrarlos a ciegas ni reinterpretar un JSON antiguo de modo clasico o v2 como si fuera v3. La compatibilidad historica del motor no equivale a disponer de un selector visible.
- Semantica: compra y venta son bloques independientes; basta una senal activa verdadera (OR) y deben cumplirse todos los filtros activos (AND) sobre la misma vela. Condiciones OFF no participan. Los filtros internos de EMA no equivalen a los filtros globales de compra.
- Vista: `templates/_tab_ema.html` presenta seis condiciones principales y doce adicionales por cada lado, con ajustes temporales, umbrales, controles ON/OFF, roles, ayudas y expresion de resumen. `templates/index.html` participa en el formulario. `routes/main_bp.py` y `routes/config_helpers.py` reciben y normalizan los datos.
- Historial SQL: `routes/helpers.py` / `_build_strategy_short_title()` debe reconocer EMA cuando existan condiciones `ema_v3_buy_*` o `ema_v3_sell_*` **activadas**, no por la sola presencia de parametros, roles o umbrales. Debe conservar deteccion de EMA clasica y otros indicadores, asi como `BASE` para estrategias sin indicadores. La etiqueta se genera para la presentacion y su correccion no exige reescribir operaciones SQL.
- Pruebas de contrato: `tests/unit/test_ema_unificacion_referencia.py`, `tests/unit/test_ema_unificacion_contrato.py` y `tests/unit/test_ema_titulo_unificado.py`. Suite completa comunicada tras los cambios: **425 passed** en ENVY-JUANTXU el 02/12/2026.
- Verificacion empirica: tandas 60 y 61 coinciden en rendimiento agregado, operaciones por activo y, segun la comprobacion comunicada, detalle de los 24 registros operativos. Esto confirma la regresion concreta, no una equivalencia universal de todas las configuraciones ni resuelve la auditoria pendiente de causalidad y ejecucion.
- Seguridad de despliegue: cambios solo en ENVY-JUANTXU; commits locales autorizados `b3ece43`, `ab7b171`, `525e6c3`; sin push ni cambios de TradingCorePro. Conservar stashes y modificaciones locales ajenas a EMA.

## 12. Entornos de desarrollo y producción — 02/12/2026

| Entorno | Equipo | Función | Web | PostgreSQL |
|---|---|---|---|---|
| TradingCoreOld | ENVY-JUANTXU | Desarrollo y pruebas | 127.0.0.1:5001 | 5433, clúster embebido independiente |
| TradingCorePro | DESKTOP-1A1F26I | Producción | Sin cambios en esta migración | Sin cambios en esta migración |
| Respaldo de origen | HP250-ELENA | Recuperación de la migración | Detenido al transferir | Detenido al transferir |
| AutoPromjet | ENVY-JUANTXU | Aplicación independiente | 5000 (asignación prevista) | 5432, servicio AutoPromjetPostgreSQL |

- TradingCoreOld utiliza `C:\Users\juant\Proyectos\Python\TradingCore`, `.venv` con Python 3.13.7 y PostgreSQL embebido 16.11 en `data_pg`. Las bases de datos son independientes; no dirigir las pruebas a producción.
- `start_web.bat` y `stop_web.bat` seleccionan 5001 por nombre de equipo en ENVY y conservan 5000 en otros equipos. El arranque en ENVY usa `--host=127.0.0.1 --port=5001 --no-debug --no-reloader`. `app.py` ya admite puerto por argumento o `TRADINGCORE_WEB_PORT`; no fue necesario modificarlo. Los scripts de diagnóstico que aún referencian 5000 deben revisarse antes de utilizarlos en ENVY.
- El lanzador de parada comprueba módulo y puerto en la línea de comandos del proceso web antes de terminarlo; PostgreSQL se detiene por directorio de datos. El arranque comprueba disponibilidad del puerto SQL, no identidad del clúster, por lo que conviene verificar `pg_ctl status -D data_pg` ante conflictos.
- Validación del 02/12/2026: arranque y parada con código 0, HTTP 200 en `/login`, puertos 5001/5433 liberados al parar, sin procesos residuales detectados; servicio AutoPromjetPostgreSQL activo en 5432 durante todo el ciclo. No se probó ambas webs simultáneamente.
- Scheduler de desarrollo no activado: tarea `Backtest` deshabilitada y ningún proceso detectado durante las comprobaciones. Los archivos PID/estado heredados no equivalen a ejecución activa. Auditar arranque automático, configuración por usuario y correo antes de habilitarlo.
- La transferencia física y el respaldo SQL lógico se conservaron por separado. La restauración lógica no está validada. Mantener secretos, datos y respaldos fuera de Git y de los paquetes compartidos con ChatGPT.
- La promoción de mejoras desde ENVY a producción exige revisión de cambios, pruebas y autorización explícita. Los resultados del laboratorio no implican despliegue ni equivalencia universal.

## 13. Organización del repositorio y vistas operativas — 02/12/2026

- Código versionado: `trading_engine/`, `scenarios/`, `scripts/`, `tests/`; documentación vigente en `docs/`, automatización en `.github/`. Mantener las rutas operativas existentes.
- Datos e infraestructura locales: `Data_Files/`, `data_pg/`, `pgsql/`, `.venv/`, `logs/`, resultados y configuraciones locales de `Backtesting/`. No trasladar ni versionar datos sensibles o generados; consultar `.gitignore` para las reglas concretas. Se normalizó la ruta de configuraciones JSON y se añadieron `.pytest_cache/` y `/Data_Files/*.zip`.
- Materiales históricos de desarrollo: `C:\Users\juant\Proyectos\Python\TradingCore_Archivo`, fuera del repositorio; 36 elementos archivados con manifiestos y registros de movimientos. No constituye por sí solo un respaldo independiente del equipo.
- Historial SQL (`d416c5b`): `_tab_historial.html` muestra número de activos con símbolos en ayuda emergente, mantiene detalle individual y acciones; fecha y estado de cada activo permanecen en el detalle. Configuración y descarga CSV verificadas; borrado no ejecutado.
- Scheduler (`bd81466`): `_tab_scheduler.html` muestra monitorización sin botones manuales de inicio/parada/refresco; `index.html` programa consultas cada 15 s con comprobación de visibilidad. Se observaron respuestas HTTP 200; no se verificó la suspensión en pestaña oculta. La administración prevista es desde Windows; funciones y endpoints de control no quedan deshabilitados por retirar botones. Auditar permisos, estado heredado, jobs, arranque y correo antes de activar.
- Suite comunicada después de la limpieza: 425 pruebas superadas en 16.42 s. El informe `docs/Informe_auditoria_TradingCore.md` es una referencia histórica del commit `9bca38b`, pendiente de contrastar con el código vigente.
