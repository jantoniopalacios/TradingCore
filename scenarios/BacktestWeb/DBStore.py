"""
Módulo: DBStore.py
Responsabilidad: Persistencia robusta de resultados de backtesting.
Diseño: Capa de abstracción que limpia y valida datos antes de la inserción en SQL.
"""

import json
import logging
import numpy as np
import pandas as pd
from .database import db, ResultadoBacktest, Trade
from .execution_metadata import EXECUTION_STATE_KEY, stored_execution_state
from trading_engine.core.history_metrics import HISTORY_METRICS_KEY, stored_history_metrics
from trading_engine.core.history_indicators import HISTORY_INDICATORS_KEY, stored_history_indicators, PERIOD_KEYS

logger = logging.getLogger(__name__)
GRAPH_SNAPSHOT_PREFIX = "__GRAPH_SNAPSHOT_JSON__:"

def _clean_value(val, default=0.0, dtype=float):
    """
    Limpia valores conflictivos (N/A, NaN, Inf) generados por motores de cálculo.
    Evita que el hilo de ejecución se rompa por errores de conversión.
    """
    if val is None or (isinstance(val, str) and val.strip().upper() in ['N/A', 'NAN', 'NONE', '']):
        return dtype(default)
    try:
        # Manejo de infinitos para datos financieros
        if dtype == float:
            v = float(val)
            return v if np.isfinite(v) else default
        return dtype(val)
    except (ValueError, TypeError):
        return dtype(default)

def _optional_number(value):
    """Un valor no aplicable no equivale a un coste o PnL de cero."""
    try:
        number = float(value)
        return number if np.isfinite(number) else None
    except (TypeError, ValueError):
        return None


def _is_confirmed_journal_row(row):
    tag = row.get('Trade_Tag')
    return isinstance(tag, str) and bool(tag)


def _journal_context(row, config):
    kind = row.get('Tipo')
    if kind not in ('COMPRA', 'VENTA', 'ACT_SL') or row.get('Estado') == 'PENDIENTE':
        raise ValueError('El historial SQL solo admite ejecuciones confirmadas y ACT_SL')
    raw = row.get('Signal_Context') or '{}'
    context = json.loads(raw) if isinstance(raw, str) else dict(raw)
    size = _optional_number(row.get('Size'))
    context['execution'] = {
        'model': config.get('execution_model'),
        'model_version': config.get('execution_model_version'),
        'status': 'stop_update' if kind == 'ACT_SL' else 'executed',
        'size': int(size) if size is not None else None,
        # La VENTA incluye la comision total (entrada + salida) nativa.
        'commission_total': _optional_number(row.get('Comision_Total')) if kind == 'VENTA' else None,
    }
    return json.dumps(context, ensure_ascii=False)


def _trade_date(row):
    value = row.get('Fecha')
    if value is not None and not pd.isna(value) and str(value).strip():
        return str(value)
    return None if isinstance(row.name, (int, np.integer)) else str(row.name)


def save_backtest_run(user_id, stats, config_dict, trades_df, grafico_html=None, graph_snapshot_payload=None, notes=None, *, execution_state=None, history_metrics=None, history_indicators=None, commit=True):
    """
    Gestiona la persistencia de un backtest completo en PostgreSQL.
    Normaliza los datos de entrada para asegurar compatibilidad con el esquema.
    Con commit=False prepara el resultado en la transaccion abierta, sin publicarlo.
    """
    try:
        # 1. Mapeo de Parámetros Técnicos a JSON seguro
        # Solo guardamos tipos primitivos para evitar errores de serialización
        serializable_config = {
            str(k): v for k, v in config_dict.items() 
            if k not in (EXECUTION_STATE_KEY, HISTORY_METRICS_KEY, HISTORY_INDICATORS_KEY) and isinstance(v, (int, float, str, bool))
        }
        if execution_state is not None:
            # Estos valores proceden del motor, no del formulario del usuario.
            for key in ('execution_model', 'execution_model_version'):
                serializable_config[key] = execution_state[key]
            if 'native_stop_enabled' in execution_state:
                if not isinstance(execution_state['native_stop_enabled'], bool):
                    raise ValueError('Estado de proteccion nativa invalido')
                serializable_config['native_stop_enabled'] = execution_state['native_stop_enabled']
            serializable_config['cash'] = execution_state['cash_initial']
            serializable_config['commission'] = execution_state['commission_rate']
            serializable_config[EXECUTION_STATE_KEY] = execution_state
            if stored_execution_state(serializable_config) is None:
                raise ValueError('Estado final de ejecucion invalido')
            # Un snapshot no debe guardar NaN/Inf ni objetos no serializables.
            json.dumps(execution_state, allow_nan=False)

        # Metadatos de resultado: proceden del runner, nunca de la configuracion.
        native_metrics = {}
        if history_metrics is not None:
            serializable_config[HISTORY_METRICS_KEY] = history_metrics
            if stored_history_metrics(serializable_config) is None:
                raise ValueError("Instantanea de metricas historicas invalida")
            json.dumps(history_metrics, allow_nan=False)
            native_metrics = history_metrics["metrics"]

        if history_indicators is not None:
            serializable_config[HISTORY_INDICATORS_KEY] = history_indicators
            if stored_history_indicators(serializable_config) is None:
                raise ValueError("Instantánea de indicadores históricos inválida")
            if execution_state is None or history_indicators["as_of"] != execution_state.get("as_of"):
                raise ValueError("Fecha de indicadores no coincide con el estado final")
            # Guardar los periodos realmente utilizados por el motor para
            # regenerar el grafico, no una configuracion anterior al backtest.
            for key in PERIOD_KEYS:
                serializable_config[key] = history_indicators[key]
            json.dumps(history_indicators, allow_nan=False)

        # 2. Creación del registro maestro (Resultado)
        # Usamos nombres de columnas estándar de backtesting.py con limpieza integrada
        # Los argumentos graficos legacy se aceptan por compatibilidad,
        # pero nunca se persisten en resultados nuevos.
        nuevo_resultado = ResultadoBacktest(
            usuario_id=user_id,
            id_estrategia=_clean_value(config_dict.get('tanda_id'), 1, int),
            symbol=str(stats.get('Symbol', config_dict.get('SYMBOL', 'N/A'))),
            
            # Métricas de Performance
            return_pct=_clean_value(stats.get('Return [%]')),
            max_drawdown=_clean_value(stats.get('Max. Drawdown [%]')),
            sharpe_ratio=_clean_value(stats.get('Sharpe Ratio')),
            profit_factor=_clean_value(stats.get('Profit Factor')),
            total_trades=_clean_value(stats.get('# Trades', stats.get('Total Trades')), 0, int),
            win_rate=_clean_value(stats.get('Win Rate [%]')),
            sortino_ratio=native_metrics.get('sortino_ratio'),
            expectancy=native_metrics.get('expectancy_pct'),
            
            # Configuración de la ejecución
            fecha_inicio_datos=str(config_dict.get('START_DATE', config_dict.get('start_date'))),
            fecha_fin_datos=str(config_dict.get('END_DATE', config_dict.get('end_date'))),
            intervalo=str(
                config_dict.get('INTERVAL')
                or config_dict.get('interval')
                or config_dict.get('intervalo')
                or '1d'
            ),
            cash_inicial=_clean_value(serializable_config.get('cash', config_dict.get('CASH', 10000))),
            comision=_clean_value(serializable_config.get('commission', config_dict.get('COMMISSION', 0.0))),
            
            params_tecnicos=json.dumps(serializable_config),
            notas=str(notes).strip() if notes else None,
            grafico_html=None
        )

        db.session.add(nuevo_resultado)
        db.session.flush()  # Genera el ID sin cerrar la transacción para vincular los trades

        # 3. Guardado detallado de Trades
        if trades_df is not None and not trades_df.empty:
            for _, row in trades_df.iterrows():
                # Normalizamos valores base
                size = _clean_value(row.get('Size', 0))
                confirmed = _is_confirmed_journal_row(row)
                if execution_state is not None and not confirmed:
                    raise ValueError('El diario del modelo de ejecucion requiere un tag confirmado')
                number = _optional_number if confirmed else _clean_value
                context = _journal_context(row, serializable_config) if confirmed else row.get('Signal_Context')

                t = Trade(
                    backtest_id=nuevo_resultado.id,
                    # 1. Priorizamos el 'Tipo' manual que definimos en la lógica (COMPRA/VENTA)
                    tipo=row.get('Tipo', ("BUY" if size > 0 else "SELL")),
                    
                    # 2. Capturamos el motivo (StopLoss, Cruce EMA, etc.)
                    descripcion=row.get('Descripcion', 'Estrategia'),
                    
                    # 3. Fecha (Maneja tanto el índice de backtesting.py como la columna manual)
                    fecha=_trade_date(row),

                    # 4. Datos del diario confirmado; mantener ruta historica alternativa.
                    precio_entrada=number(row.get('Precio_Entrada') if confirmed else row.get('EntryPrice', row.get('Precio_Entrada'))),
                    precio_salida=number(row.get('Precio_Salida') if confirmed else row.get('ExitPrice', row.get('Precio_Salida'))),
                    pnl_absoluto=number(row.get('PnL_Absoluto') if confirmed else row.get('PnL', row.get('PnL_Absoluto'))),
                    retorno_pct=number(row.get('Retorno_Pct') if confirmed else row.get('ReturnPct', row.get('Retorno_Pct'))),

                    # 5. Contexto de senal y datos nativos adicionales sin duplicar la contabilidad.
                    signal_context=context,
                )
                db.session.add(t)

        if commit:
            db.session.commit()
            logger.info(f"💾 [DBStore] Éxito: {nuevo_resultado.symbol} guardado (ID: {nuevo_resultado.id}).")
        return nuevo_resultado.id

    except Exception:
        db.session.rollback()
        logger.exception("[DBStore] Error al guardar el resultado del backtest")
        raise

def _reservar_id_tanda_en_transaccion(entries):
    """Asigna un id unico por usuario justo antes del guardado SQL.

    El id NO determina la antiguedad: Historial SQL ordena por fecha_ejecucion.
    PostgreSQL serializa los guardados del mismo usuario con un advisory lock
    de transaccion, compartido con la limpieza de historial.
    """
    from sqlalchemy import func, text

    usuarios = {entry["user_id"] for entry in entries}
    if len(usuarios) != 1:
        raise ValueError("Una tanda no puede mezclar usuarios")
    user_id = next(iter(usuarios))
    if isinstance(user_id, bool) or not isinstance(user_id, int) or user_id < 1:
        raise ValueError("Usuario de tanda no valido")

    if db.session.get_bind().dialect.name == "postgresql":
        db.session.execute(
            text("SELECT pg_advisory_xact_lock(:namespace, :uid)"),
            {"namespace": 18362026, "uid": user_id},
        )

    ultimo_id = db.session.query(func.max(ResultadoBacktest.id_estrategia)).filter(
        ResultadoBacktest.usuario_id == user_id
    ).scalar()
    siguiente_id = int(ultimo_id or 0) + 1
    # El orquestador comparte config_final entre las entradas. Actualizarla
    # propaga la identidad definitiva al historial y a la vista previa.
    for entry in entries:
        entry["config_dict"]["tanda_id"] = siguiente_id
    return siguiente_id


def save_backtest_batch(entries, *, asignar_tanda_segura=False):
    """Publica todos los resultados y trades de una tanda en una sola transaccion.

    Cada entrada contiene los mismos argumentos de save_backtest_run, salvo
    commit. No borra tandas anteriores ni decide si una tanda es completa.
    Con asignar_tanda_segura se reserva un id por usuario bajo bloqueo SQL.
    """
    if not entries:
        raise ValueError("No se puede guardar una tanda vacia")

    ids = []
    try:
        if asignar_tanda_segura:
            _reservar_id_tanda_en_transaccion(entries)
        for entry in entries:
            ids.append(save_backtest_run(**entry, commit=False))
        db.session.commit()
        logger.info("[DBStore] Tanda guardada atomicamente: %d resultados", len(ids))
        return ids
    except Exception:
        db.session.rollback()
        logger.exception("[DBStore] Guardado de tanda revertido; no se publican resultados parciales")
        raise

