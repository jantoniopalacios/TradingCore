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

def save_backtest_run(user_id, stats, config_dict, trades_df, grafico_html=None, graph_snapshot_payload=None, notes=None, *, commit=True):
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
            if isinstance(v, (int, float, str, bool))
        }

        # 2. Creación del registro maestro (Resultado)
        # Usamos nombres de columnas estándar de backtesting.py con limpieza integrada
        stored_graph_blob = grafico_html
        if graph_snapshot_payload:
            try:
                stored_graph_blob = GRAPH_SNAPSHOT_PREFIX + json.dumps(
                    graph_snapshot_payload,
                    ensure_ascii=False,
                    separators=(',', ':'),
                )
            except Exception as snapshot_err:
                logger.warning(f"⚠️ [DBStore] No se pudo serializar snapshot de gráfico: {snapshot_err}")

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
            
            # Configuración de la ejecución
            fecha_inicio_datos=str(config_dict.get('START_DATE', config_dict.get('start_date'))),
            fecha_fin_datos=str(config_dict.get('END_DATE', config_dict.get('end_date'))),
            intervalo=str(
                config_dict.get('INTERVAL')
                or config_dict.get('interval')
                or config_dict.get('intervalo')
                or '1d'
            ),
            cash_inicial=_clean_value(config_dict.get('CASH', 10000)),
            comision=_clean_value(config_dict.get('COMMISSION', 0.0)),
            
            params_tecnicos=json.dumps(serializable_config),
            notas=str(notes).strip() if notes else None,
            grafico_html=stored_graph_blob
        )

        db.session.add(nuevo_resultado)
        db.session.flush()  # Genera el ID sin cerrar la transacción para vincular los trades

        # 3. Guardado detallado de Trades
        if trades_df is not None and not trades_df.empty:
            for _, row in trades_df.iterrows():
                # Normalizamos valores base
                size = _clean_value(row.get('Size', 0))
                
                t = Trade(
                    backtest_id=nuevo_resultado.id,
                    # 1. Priorizamos el 'Tipo' manual que definimos en la lógica (COMPRA/VENTA)
                    tipo=row.get('Tipo', ("BUY" if size > 0 else "SELL")),
                    
                    # 2. Capturamos el motivo (StopLoss, Cruce EMA, etc.)
                    descripcion=row.get('Descripcion', 'Estrategia'),
                    
                    # 3. Fecha (Maneja tanto el índice de backtesting.py como la columna manual)
                    fecha=str(row.name if not isinstance(row.name, int) else row.get('Fecha')), 
                    
                    # 4. Precios con fallback cruzado
                    precio_entrada=_clean_value(row.get('EntryPrice', row.get('Precio_Entrada'))),
                    precio_salida=_clean_value(row.get('ExitPrice', row.get('Precio_Salida'))),
                    pnl_absoluto=_clean_value(row.get('PnL', row.get('PnL_Absoluto'))),
                    
                    # 5. Retorno: Aseguramos que no se multiplique doblemente
                    retorno_pct=_clean_value(row.get('ReturnPct', row.get('Retorno_Pct'))),

                    # 6. Snapshot de indicadores en el momento del disparo
                    signal_context=row.get('Signal_Context'),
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

