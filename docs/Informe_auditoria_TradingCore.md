# Informe de auditoría estática de TradingCore

**Nota de conservación (02/12/2026):** informe histórico del commit `9bca38b`. Se conserva como referencia para una futura auditoría; sus hallazgos, prioridades y resultados de pruebas no se han revalidado contra el código actual. Las expresiones relativas al estado del código se refieren a la instantánea auditada.

**Fuente:** `TradingCore_auditoria.zip`, aportado por el usuario. **Alcance:** revisión estática, sin ejecutar proveedores, aplicación ni base de datos. **Repositorio declarado:** `main`, HEAD `9bca38b`, sin cambios rastreados; `Data_Files/` sin seguimiento y excluido del ZIP. **Última prueba ejecutada por el usuario:** 261 passed en 29,61 s. **Stashes declarados:** `stash@{0}` (WIP tras handoff), `stash@{1}` (WIP rutas scheduler).

## Inventario y comprobaciones

- 196 entradas en el ZIP; 129 archivos Python; 23 módulos de test y 246 funciones `test_*` identificadas mediante AST (pueden producir 261 casos por parametrización).
- Análisis sintáctico de los 129 archivos Python sin errores. No equivale a ejecutar el código ni valida importaciones o dependencias instaladas.
- Capas presentes: `trading_engine/core`, `trading_engine/indicators`, `trading_engine/utils`, `trading_engine/fundamentals`, `scenarios/BacktestWeb`, `scenarios/Fundamental_Data`, `scripts/scheduler` y `tests`.
- No se han evaluado datos reales de `Data_Files`, base de datos PostgreSQL, credenciales, proveedores, configuración del servidor ni stashes.

## Coincidencias verificadas con `docs/ARCHITECTURE.md`

1. Motor: existen `trading_engine/core/Logica_Trading.py`, `Backtest_Runner.py`, indicadores y lógica de integración con BacktestWeb.
2. Fundamentales: existen `models.py`, `store.py`, `updater.py`, `bootstrap.py`, `service.py`, `legacy_adapter.py`, los proveedores Yahoo/Alpha y `valuation_cache.py`.
3. Normalización y persistencia: `FundamentalRecord` conserva `symbol`, `fiscal_date`, `reported_date`, `metric`, `value`, `provider`, `source_type`, `updated_at`; `FundamentalStore` guarda CSV por símbolo con separador `;`.
4. Fuentes: `providers/yahoo.py` utiliza resultados e income statement para EPS reciente, asociando fechas mediante heurística; `providers/alpha_vantage.py` descarga EPS histórico mediante `EARNINGS`. El código actual no descarga ingresos, cashflow y capex mediante los proveedores normalizados.
5. Bootstrap: estados persistentes `pending`, `in_progress`, `completed`, `partial`, `quota_blocked`, `no_data`, `error`; evita repetir `completed` y `no_data`; detiene el lote al agotar cuota.
6. Anti-look-ahead básico: `FundamentalStore.available_as_of()` excluye registros sin `reported_date`; `Calculos_Financieros.calcular_fullratio_OHLCV()` usa `merge_asof` diario contra `reportedDate`.
7. Valoración global: `valuation_cache.py` implementa bloqueo de archivo y escritura atómica; migración idempotente desde FR legacy y conservación de antiguos archivos. Los endpoints de dashboard `/fundamentals`, `/update`, `/evaluate`, `/update-and-evaluate`, `/<symbol>` están presentes.
8. Scheduler: `scripts/scheduler/backtest_scheduler.py` utiliza `BlockingScheduler`, zona `Europe/Madrid` y `ThreadPoolExecutor(max_workers=1)`; se mantiene separado del servicio fundamental.

## Riesgos y limitaciones comprobadas

### A1. Revisiones retrospectivas de fundamentos — prioridad alta

`trading_engine/fundamentals/store.py`, `_normalize_df()`: deduplica por `symbol,fiscal_date,metric,provider` y retiene la fila con `updated_at` más reciente. No existe historial de versiones del valor. Un backtest histórico puede, potencialmente, utilizar una versión revisada después de su fecha objetivo pese a que el `reported_date` original sea antiguo. Requiere diseño de datos point-in-time si se aspira a rigor histórico fuerte. No está demostrado que haya afectado a backtests concretos.

### A2. Cobertura cuantitativa, no consecutiva — prioridad alta

`trading_engine/fundamentals/bootstrap.py`: `completed` se determina con `coverage['unique_fiscal_periods'] >= 20`. `store.py/coverage_summary()` cuenta fechas fiscales pero no exige 20 trimestres consecutivos, vigencia, moneda, fecha de publicación ni cobertura conjunta de métricas. Válido como criterio actual de EPS, insuficiente para definir histórico de FCF.

### A3. Modelo de datos insuficiente para multifuente multiperiodo — prioridad alta

`models.py` y `store.py`: faltan identificador empresarial independiente del ticker, periodicidad, moneda, unidades, documento de origen e historial de revisiones. La clave de deduplicación no incorpora periodicidad ni versión. No fusionar símbolos de distintos mercados sin conciliación de emisor, clases de acciones, unidades y divisa.

### A4. Escritura de CSV fundamentales sin atomicidad/bloqueo — prioridad media

`FundamentalStore.save()` escribe mediante `normalized.to_csv(path,...)` directamente. En cambio `valuation_cache.py` dispone de `_valuation_cache_lock()` y `_write_atomic()`. La futura concurrencia entre actualización de fundamentales y lectores puede exponer lecturas parciales o pérdida de actualizaciones. No hay evidencia de una incidencia actual.

### A5. Asociación Yahoo por proximidad temporal — prioridad media

`providers/yahoo.py`, `_match_reported_date()`: selecciona el primer evento posterior al fin fiscal dentro de 120 días sin cotejar que `reported_eps` y `diluted_eps` correspondan al mismo período. La heurística está documentada, pero la asociación requiere validación; potencialmente reutiliza eventos en casos anómalos. No se inventan fechas sintéticas.

### A6. El servicio y el bootstrap solo informan EPS — prioridad media

`service.py` llama a `coverage_summary(symbol)` sin métrica explícita y hereda `diluted_eps`. `providers/alpha_vantage.py` solo consulta `EARNINGS`; `providers/yahoo.py` solo emite `diluted_eps`. El prototipo externo de ingresos/OCF/CapEx no está incorporado a este código de producción. El `Free Cash Flow` aparece en cálculos legacy (`trading_engine/utils/Calculos_Financieros.py`), no como histórico normalizado multiproveedor.

## Discrepancias y desactualización de documentación

- `docs/PROJECT_HANDOFF.md` se ancla en commit funcional `836b839` y al estado de `origin/main` anterior al push final. El HEAD verificado en el ZIP es `9bca38b`; este último commit es documental, no una nueva funcionalidad.
- El handoff conserva referencia al stash scheduler, pero no documenta por separado `stash@{0}` (WIP tras handoff).
- La «primera tarea recomendada» del handoff sigue siendo simplificación de UX del dashboard; la prioridad actual del usuario es primero auditar y posteriormente estudiar cobertura de 20 trimestres, multiproveedor, cashflow y FCF.
- La sección final «Comandos de reanudación» de `PROJECT_HANDOFF.md` inicia un bloque de código Markdown que queda sin cierre en el archivo aportado.
- `docs/ARCHITECTURE.md` mantiene como fuente normalizada únicamente EPS, coherente con el código. No debe actualizarse para afirmar que la ampliación a FCF esté implementada.

## No verificado

- Ejecución real Flask, PostgreSQL, correo, scheduler y permisos de acceso.
- Datos de mercado existentes, completitud de `Data_Files/Fundamentals/`, estados reales de bootstrap y valoración global acumulada.
- Contenido de los dos stashes o su eventual efecto.
- Ausencia de claves incrustadas en la copia: no se realizó una auditoría exhaustiva de secretos.
- Integridad de importaciones/dependencias en el entorno Windows: el análisis sintáctico es distinto de la suite de ejecución (261 pruebas aportadas por el usuario).

## Recomendación priorizada

1. Actualizar `PROJECT_HANDOFF.md` **después de consensuar el diagnóstico**, sin tocar el código: HEAD actual, dos stashes, prioridades actuales y hechos del prototipo claramente separados de producción.
2. Mantener sin cambios las fórmulas PER/LTM/PER M5Y/MoS/Full Ratio y su comportamiento temporal actual hasta contar con pruebas de regresión específicas.
3. Antes de introducir nuevas métricas, diseñar contrato normalizado de empresa/instrumento, moneda/unidad, periodicidad, fuente, fechas y revisiones point-in-time.
4. Definir una evaluación por métrica de 20 trimestres consecutivos, con `reported_date` verificable, comparación de fuentes y excepciones sectoriales (especialmente bancos).
5. Diseñar actualización de fundamentales independiente del scheduler de backtests, con protección de escritura concurrente y sin llamadas externas en pruebas.
6. Si se desea una auditoría funcional de producción, preparar verificaciones locales de solo lectura de tamaños/cobertura de cachés y configuración, una por turno.

**Estado:** documento de diagnóstico, no instrucciones de cambio. No se ha modificado el repositorio local.
