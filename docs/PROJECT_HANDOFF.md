# TradingCore - Handoff de continuidad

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
