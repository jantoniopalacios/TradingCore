# engines/trading_engine/src/trading_engine/core/Backtest_Runner.py

import pandas as pd
from backtesting import Backtest
from backtesting import Strategy
from typing import Type, List, Dict, Any, Tuple
import logging
import math

# Se importa Logica_Trading para asegurar que se carga antes de la ejecución
from trading_engine.core import Logica_Trading 
from trading_engine.core.constants import COLUMNAS_HISTORICO # Reutilizamos la constante de columnas
from trading_engine.core.constants import REQUIRED_COLS # Si tienes esta constante, asegúrate de que esté en constants.py

logger = logging.getLogger("Backtest_Runner")
StrategySelf = Type[Strategy]
from trading_engine.core.history_metrics import capture_history_metrics
from trading_engine.core.history_indicators import capture_history_indicators
from trading_engine.core.execution_model import (
    EXECUTION_MODEL_DEFAULT, EXECUTION_MODEL_VERSION, EXECUTION_STATE_SCHEMA,
    validate_execution_model as _execution_model,
)


def _open_positions(strategy):
    return [
        {"tag": trade.tag, "entry_price": float(trade.entry_price),
         "entry_time": trade.entry_time.isoformat(), "size": int(trade.size),
         "stop": float(trade.sl) if trade.sl is not None else None,
         "market_value": float(trade.value),
         # En una operacion abierta pl no incluye las comisiones finales.
         "unrealized_pnl_gross": float(trade.pl)}
        for trade in strategy.trades
    ]


def _execution_snapshot(stats, strategy, positions, pending, cash, commission):
    """Estado final por activo, no una cartera con capital compartido."""
    return {
        "schema_version": EXECUTION_STATE_SCHEMA,
        "scope": "simulated",
        "capital_scope": "per_symbol",
        "execution_model": stats["execution_model"],
        "execution_model_version": stats["execution_model_version"],
        "native_stop_enabled": bool(getattr(strategy, "native_stop_enabled", False)),
        "as_of": strategy.data.index[-1].isoformat(),
        "last_close": float(strategy.data.Close[-1]),
        "equity_final": float(stats["Equity Final [$]"]),
        "cash_initial": float(cash),
        "commission_rate": float(commission),
        "closed_trades": int(stats["# Trades"]),
        "open_positions": positions,
        "pending_signals": pending,
    }


def _safe_float(value, default: float = 0.0) -> float:
    if value is None:
        return float(default)
    if isinstance(value, (int, float)):
        try:
            return float(value)
        except Exception:
            return float(default)
    text = str(value).strip().replace(',', '.')
    if text == '':
        return float(default)
    try:
        return float(text)
    except Exception:
        return float(default)

# ----------------------------------------------------------------------
# --- FUNCIONES CENTRALES DEL MOTOR DE EJECUCIÓN ---
# ----------------------------------------------------------------------

def run_backtest_for_symbol(
    data_clean: pd.DataFrame,
    strategy_class: StrategySelf,
    symbol: str,
    cash: float,
    commission: float,
    stoploss_percentage: float,
    logger: logging.Logger,
    *, execution_model: str = EXECUTION_MODEL_DEFAULT,
) -> Tuple[Dict[str, Any], List[Dict[str, Any]], Backtest]:
    """
    Ejecuta un backtest para un único símbolo.
    
    Retorna: (Estadísticas, Log de Trades, Objeto Backtest)
    """

    execution_model = _execution_model(execution_model)
    native_stops = hasattr(strategy_class, "native_stop_enabled")
    if native_stops:
        try:
            stoploss_percentage = float(stoploss_percentage)
        except (TypeError, ValueError) as exc:
            raise ValueError("El stop base nativo requiere una fraccion numerica") from exc
        if not math.isfinite(stoploss_percentage) or not 0 < stoploss_percentage < 1:
            raise ValueError("El stop base nativo requiere 0 < stoploss_percentage_below_close < 1")

    # --- Configurar variables de control por símbolo (inyección en la clase) ---
    strategy_class.ticker = symbol 
    strategy_class.trades_list = [] # Limpiar la lista de trades antes de cada ejecución
    strategy_class.stoploss_percentage_below_close = stoploss_percentage 
    
    logger.info(f"Símbolo {symbol}: Ejecutando backtest con Cash={cash}, Commission={commission}")

    # 🎯 INICIALIZACIÓN Y EJECUCIÓN DEL BACKTEST 🎯
    bt = Backtest(
        data_clean,
        strategy_class, 
        cash=cash,
        commission=commission,
        trade_on_close=(execution_model == "close_close"),
        # No reprocesar la ultima vela ni convertir posiciones en ventas ficticias.
        finalize_trades=False,
    )

    stats = bt.run(native_stop_enabled=True) if native_stops else bt.run()
    
    # Recolección de Resultados (Stats)
    stats_dict = stats.copy()
    stats_dict["execution_model"] = execution_model
    stats_dict["execution_model_version"] = EXECUTION_MODEL_VERSION
    stats_dict["Open Trades"] = len(stats._strategy.trades)
    
    # System proyecta el historial desde las operaciones nativas confirmadas.
    # Se conserva la interfaz para otras estrategias que aun no usan el diario.
    strategy = stats._strategy
    if hasattr(strategy, 'build_trade_history'):
        trades_log = strategy.build_trade_history(stats['_trades'], exclude_finalization=False)
    else:
        trades_log = strategy.trades_list
    
    # 🔧 ORDENAR TRADES POR FECHA (Fix para problema de ordenamiento temporal)
    if trades_log and len(trades_log) > 0:
        # Ordenar por fecha de entrada (o fecha disponible)
        try:
            trades_log = sorted(trades_log, key=lambda x: x.get('Fecha', x.get('Entry Time', '')))
        except Exception:
            # Si falla el ordenamiento, al menos logear el warning
            logger.warning(f"No se pudo ordenar trades_log para {symbol}")
    
    # Se devuelve el objeto bt para que el ESCENARIO (Web) pueda generar el gráfico HTML.
    return stats_dict, trades_log, bt

# ----------------------------------------------------------------------

def run_multi_symbol_backtest(
    stocks_data: Dict[str, pd.DataFrame],
    strategy_class: StrategySelf,
    params_generales: Dict[str, Any],
    symbols_to_process: List[str],
    required_period: int,
    logger: logging.Logger
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Backtest]]:
    """
    Función maestra para ejecutar el backtest en múltiples símbolos, devolviendo resultados 
    estructurados y los objetos Backtest para la generación de gráficos en el escenario.
    """
    
    resultados_finales = []
    all_trades = []
    pending_signals = {}
    open_positions = {}
    execution_states = {}
    history_metrics = {}
    history_indicators = {}
    symbol_diagnostics = []
    # Almacena los objetos Backtest (bt) por símbolo
    backtest_objects = {} 
    
    # Extracción de parámetros genéricos
    cash = _safe_float(params_generales.get('cash', 10000), 10000.0)
    commission = _safe_float(params_generales.get('commission', 0.0), 0.0)
    stoploss_percentage = _safe_float(params_generales.get('stoploss_percentage_below_close', 0.0), 0.0)
    execution_model = _execution_model(params_generales.get('execution_model', EXECUTION_MODEL_DEFAULT))
    
    # Definición de columnas requeridas (usando la constante de core)
    # NOTA: Asegúrate de que REQUIRED_COLS esté definido en trading_engine.core.constants
    # Determina columnas requeridas según config
    fundamental_active = params_generales.get('Margen_Seguridad_Active', False)
    base_cols = ["Open", "High", "Low", "Close", "Volume"]
    fundamental_cols = ["Margen de seguridad", "LTM EPS"]

    for symbol in symbols_to_process:
        logger.info(f"--- Procesando (Runner): {symbol} ---")
        data_for_symbol = stocks_data.get(symbol)
        if data_for_symbol is None:
            logger.warning(f"Símbolo {symbol}: Datos no encontrados. Saltando.")
            symbol_diagnostics.append({
                "symbol": symbol,
                "status": "missing_market_data",
                "message": "Sin datos de mercado descargados para el símbolo.",
                "required_period": required_period,
                "candle_count": 0,
            })
            continue

        # Selecciona columnas según si el filtro fundamental está activo
        if fundamental_active:
            required_cols = base_cols + fundamental_cols
        else:
            required_cols = base_cols

        # Solo filtra columnas que existan en el DataFrame
        cols_present = [col for col in required_cols if col in data_for_symbol.columns]
        data_clean = data_for_symbol[cols_present].copy().dropna()
        candle_count = len(data_clean)

        if data_clean.empty or candle_count < required_period:
            logger.warning(f"Símbolo {symbol}: Datos insuficientes después de limpieza ({candle_count} velas). Mínimo requerido: {required_period}. Saltando.")
            symbol_diagnostics.append({
                "symbol": symbol,
                "status": "insufficient_data",
                "message": f"Datos insuficientes tras limpieza: {candle_count} velas (mínimo {required_period}).",
                "required_period": required_period,
                "candle_count": candle_count,
            })
            continue

        # 2. Ejecutar backtest para el símbolo
        try:
            stats_dict, trades_log, bt_obj = run_backtest_for_symbol(
                data_clean,
                strategy_class,
                symbol,
                cash,
                commission,
                stoploss_percentage,
                logger,
                execution_model=execution_model,
            )
        except Exception as e:
            logger.exception(f"Error CRÍTICO durante la ejecución del backtest para {symbol}")
            symbol_diagnostics.append({
                "symbol": symbol,
                "status": "backtest_error",
                "message": f"{type(e).__name__}: {e}",
                "required_period": required_period,
                "candle_count": candle_count,
            })
            continue

        # 3. Recolección de resultados
        all_trades.extend(trades_log)
        strategy = stats_dict["_strategy"]
        pending_signals[symbol] = getattr(strategy, "pending_signals", [])
        open_positions[symbol] = _open_positions(strategy)
        execution_states[symbol] = _execution_snapshot(
            stats_dict, strategy, open_positions[symbol], pending_signals[symbol], cash, commission,
        )
        history_metrics[symbol] = capture_history_metrics(stats_dict)
        # Captura informativa sobre las mismas velas y periodos del grafico.
        # No se registra en Strategy.I ni se modifica el estado de ejecucion.
        try:
            history_indicators[symbol] = capture_history_indicators(
                strategy.data.Close.s,
                getattr(strategy, 'momentum_period', 14),
                getattr(strategy, 'momentum_ema_period', 9),
            )
        except (ValueError, TypeError, OverflowError) as exc:
            # Una serie no acreditable no debe provocar la perdida de los
            # resultados economicos ya calculados de este activo o de la tanda.
            logger.warning("Símbolo %s: instantánea técnica no disponible: %s", symbol, exc)
        backtest_objects[symbol] = bt_obj
        symbol_diagnostics.append({
            "symbol": symbol,
            "status": "processed",
            "message": f"Procesado correctamente con {int(stats_dict.get('# Trades', 0))} operaciones.",
            "required_period": required_period,
            "candle_count": candle_count,
            "total_trades": int(stats_dict.get("# Trades", 0)),
            "return_pct": round(float(stats_dict.get("Return [%]") if pd.notna(stats_dict.get("Return [%]")) else 0.0), 2),
        })
        
        # Recolección de estadísticas resumidas con protección contra pd.NA
        resultados_finales.append({
            "Symbol": symbol,
            "Sharpe Ratio": round(float(stats_dict.get("Sharpe Ratio") if pd.notna(stats_dict.get("Sharpe Ratio")) else 0.0), 2),
            "Max. Drawdown [%]": round(float(stats_dict.get("Max. Drawdown [%]") if pd.notna(stats_dict.get("Max. Drawdown [%]")) else 0.0), 2),
            "Profit Factor": round(float(stats_dict.get("Profit Factor") if pd.notna(stats_dict.get("Profit Factor")) else 0.0), 2),
            "Return [%]": round(float(stats_dict.get("Return [%]") if pd.notna(stats_dict.get("Return [%]")) else 0.0), 2),
            "Total Trades": int(stats_dict.get("# Trades", 0)),
            "Win Rate [%]": round(float(stats_dict.get("Win Rate [%]") if pd.notna(stats_dict.get("Win Rate [%]")) else 0.0), 2),
        })
            
    resultados_df = pd.DataFrame(resultados_finales)
    trades_df = pd.DataFrame(all_trades)
    
    # 🔧 ORDENAR TRADES POR FECHA (Fix para problema multi-símbolo temporal)
    if not trades_df.empty and 'Fecha' in trades_df.columns:
        trades_df = trades_df.sort_values('Fecha', kind='stable').reset_index(drop=True)
    elif not trades_df.empty and 'Entry Time' in trades_df.columns:
        trades_df = trades_df.sort_values('Entry Time').reset_index(drop=True)

    processed_count = len([d for d in symbol_diagnostics if d.get('status') == 'processed'])
    skipped_count = len(symbol_diagnostics) - processed_count
    resultados_df.attrs['pending_signals'] = pending_signals
    resultados_df.attrs['open_positions'] = open_positions
    resultados_df.attrs['execution_states'] = execution_states
    resultados_df.attrs['history_metrics'] = history_metrics
    resultados_df.attrs['history_indicators'] = history_indicators
    resultados_df.attrs['execution_model'] = execution_model
    resultados_df.attrs['execution_model_version'] = EXECUTION_MODEL_VERSION
    resultados_df.attrs['symbol_diagnostics'] = symbol_diagnostics
    resultados_df.attrs['processed_symbols_count'] = processed_count
    resultados_df.attrs['skipped_symbols_count'] = skipped_count
    trades_df.attrs['symbol_diagnostics'] = symbol_diagnostics
    
    return resultados_df, trades_df, backtest_objects