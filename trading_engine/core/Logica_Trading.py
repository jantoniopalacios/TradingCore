"""
El fichero Logica_Trading.py contiene las funciones centrales que definen el comportamiento y las reglas de decisión de la 
estrategia de backtesting System.

ACTUALIZACIÓN: Este módulo ahora actúa como COORDINADOR, delegando la lógica específica de cada indicador 
a los módulos de la carpeta 'indicators' para mejorar la modularidad y el mantenimiento.
"""

from backtesting.lib import crossover
import json
import pandas as pd
import numpy as np

# Importación del módulo auxiliar para los estados
from trading_engine.utils.Calculos_Tecnicos import verificar_estado_indicador 

# --- NUEVAS IMPORTACIONES DE MÓDULOS (Lógica Delegada) ---
from trading_engine.indicators.Filtro_EMA import update_ema_state, check_ema_buy_signal, apply_ema_global_filter, check_ema_sell_signal
from trading_engine.indicators.Filtro_RSI import update_rsi_state, check_rsi_buy_signal, apply_rsi_global_filter, check_rsi_sell_signal
from trading_engine.indicators.Filtro_MACD import update_macd_state, check_macd_buy_signal, check_macd_sell_signal
from trading_engine.indicators.Filtro_Stochastic import update_oscillator_state, check_oscillator_buy_signal, check_oscillator_sell_signal
from trading_engine.indicators.Filtro_MoS import update_mos_state, apply_mos_filter
from trading_engine.indicators.Filtro_Volume import update_volume_state, apply_volume_filter

# 🟢 NUEVA IMPORTACIÓN: Bandas de Bollinger
from trading_engine.indicators.Filtro_BollingerBands import update_bb_state, check_bb_buy_signal, check_bb_sell_signal

# 🟡 NUEVA IMPORTACIÓN: Filtro ATR (Volatilidad)
from trading_engine.indicators.Filtro_ATR import apply_atr_range_filter
from trading_engine.indicators.Filtro_Momentum import (
    BUY_CONDITIONS, SELL_CONDITIONS, GLOBAL_CONDITIONS,
    momentum_conditions, evaluate_momentum_block, evaluate_momentum_global,
)

# Importación para tipado (asumiendo que System es la clase que se usa como self)
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from estrategia_system import System as StrategySelf 

# ----------------------------------------------------------------------
# --- FUNCIONES AUXILIARES PARA LOGS ---
# ----------------------------------------------------------------------
import logging
logger = logging.getLogger('Logica_Trading')

# ---------------------------------------------------------------------------
# Modelo de trailing stop: política de producción confirmada = "close" (Close/Close).
#   "close" → max_price se actualiza con Close[-1]  [PRODUCCION]
#   "high"  → max_price se actualiza con High[-1]   [solo para comparativas A/B]
#
# Comparativa A/B ejecutada el 2026-03-18 sobre ZTS y SAN.MC (1d, stop=0.10):
#   Close/Close: ZTS -14.14% / SAN.MC +199.21%
#   High/Close:  ZTS -19.90% / SAN.MC +191.76%
# → Close/Close superior en 5.76pp (ZTS) y 7.45pp (SAN.MC) con stop=0.10.
# → Decisión: mantener "close". Ver docs/Guides/QUICK_START_BACKTEST_WEB.md §10.
#
# Para cambiar solo en scripts externos (compare_trailing_model.py);
# nunca modificar manualmente en producción.
# ---------------------------------------------------------------------------
_trailing_ref: str = "close"


def _as_bool(value):
    """Normaliza bool para aceptar valores string/numericos de formularios."""
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value != 0
    if isinstance(value, str):
        return value.strip().lower() in {'1', 'true', 'on', 'yes', 'si', 'sí'}
    return bool(value)


def _macd_has_buy_signal_enabled(strategy_self: 'StrategySelf') -> bool:
    """Indica si MACD aporta una vía técnica de compra configurada."""
    return (
        _as_bool(getattr(strategy_self, 'macd', False)) and
        str(getattr(strategy_self, 'macd_buy_logic', 'None')).strip().lower() in {
            'macd_cruce_up', 'macd_histogram_buy'
        }
    )


def _macd_has_sell_signal_enabled(strategy_self: 'StrategySelf') -> bool:
    """Indica si MACD aporta una vía técnica de venta configurada."""
    return (
        _as_bool(getattr(strategy_self, 'macd', False)) and
        str(getattr(strategy_self, 'macd_sell_logic', 'None')).strip().lower() in {
            'macd_cruce_down', 'macd_histogram_sell'
        }
    )

def _stoch_has_buy_signal_enabled(strategy_self: 'StrategySelf', prefix: str) -> bool:
    """Indica si una variante Stochastic aporta una vía técnica de compra configurada."""
    if not _as_bool(getattr(strategy_self, prefix, False)):
        return False

    buy_logic = str(
        getattr(strategy_self, f"{prefix}_buy_logic", "None")
    ).strip().lower()

    return buy_logic in {
        f"{prefix}_minimo",
        f"{prefix}_ascendente",
    }


def _stoch_has_sell_signal_enabled(strategy_self: 'StrategySelf', prefix: str) -> bool:
    """Indica si una variante Stochastic aporta una vía técnica de venta configurada."""
    if not _as_bool(getattr(strategy_self, prefix, False)):
        return False

    sell_logic = str(
        getattr(strategy_self, f"{prefix}_sell_logic", "None")
    ).strip().lower()

    return sell_logic in {
        f"{prefix}_maximo",
        f"{prefix}_descendente",
    }

def _momentum_roles(strategy, side):
    conditions = BUY_CONDITIONS if side == 'buy' else SELL_CONDITIONS
    return {key: getattr(strategy, f'momentum_{side}_{key}', 'off') for key in conditions}


def _momentum_has_signal(strategy, side):
    return _as_bool(getattr(strategy, 'momentum_active', False)) and 'signal' in _momentum_roles(strategy, side).values()


def _momentum_window(strategy):
    # Arrays precalculados en init; nunca consultar valores posteriores a next.
    end = len(strategy.data.Close)
    start = max(0, end - 3)
    a = getattr(strategy, '_momentum_values', None)
    b = getattr(strategy, '_momentum_ema_values', None)
    if a is None or b is None:
        return [], []
    return a[start:end], b[start:end]


def _momentum_states(strategy):
    return momentum_conditions(*_momentum_window(strategy))


def _momentum_signal(strategy, side):
    if not _momentum_has_signal(strategy, side):
        return False, None
    passed, reasons = evaluate_momentum_block(_momentum_states(strategy), _momentum_roles(strategy, side), side)
    return passed, ('Momentum: ' + ', '.join(reasons)) if passed else None


def _momentum_global_permits(strategy):
    if not _as_bool(getattr(strategy, 'momentum_active', False)):
        return True
    filters = {key: _as_bool(getattr(strategy, f'momentum_global_{key}', False)) for key in GLOBAL_CONDITIONS}
    return evaluate_momentum_global(_momentum_states(strategy), filters) if any(filters.values()) else True


def _has_technical_buy_signals_enabled(strategy_self: 'StrategySelf') -> bool:
    """Determina si existe alguna vía técnica de compra que desplace el fallback B&H."""
    rsi_tiene_switches_compra = (
        getattr(strategy_self, 'rsi', False) and (
            getattr(strategy_self, 'rsi_minimo', False) or
            getattr(strategy_self, 'rsi_ascendente', False)
        )
    )
    if int(getattr(strategy_self, 'ema_config_version', 1) or 1) in (2, 3):
        # Incluso un bloque v2 vacío desactiva el fallback B&H;
        # solo otras señales técnicas pueden producir compras.
        ema_buy_active = True
    else:
        ema_buy_active = getattr(strategy_self, 'ema_cruce_signal', False)
    return bool(
        ema_buy_active or
        _momentum_has_signal(strategy_self, "buy") or
        rsi_tiene_switches_compra or
        _macd_has_buy_signal_enabled(strategy_self) or
        _stoch_has_buy_signal_enabled(strategy_self, 'stoch_fast') or
        _stoch_has_buy_signal_enabled(strategy_self, 'stoch_mid') or
        _stoch_has_buy_signal_enabled(strategy_self, 'stoch_slow') or
        (
            _as_bool(getattr(strategy_self, 'bb_active', False))
            and _as_bool(getattr(strategy_self, 'bb_buy_crossover', False))
        )
    )

def _build_signal_context(strategy_self: 'StrategySelf', trigger_indicators: dict, precio_close: float, stop_loss=None) -> str:
    """
    Construye un snapshot JSON con los valores actuales de todos los indicadores activos
    en el momento en que se dispara una señal de compra o venta.

    El JSON resultante permite análisis posterior: qué indicador disparó la señal,
    con qué valor y cuál era el límite/umbral configurado en ese instante.

    Returns
    -------
    str
        JSON serializado listo para almacenar en la columna `signal_context` de Trade.
    """

    def _safe_float(val, decimals=4):
        """Convierte un valor a float redondeado de forma segura."""
        try:
            if val is None:
                return None
            f = float(val)
            return round(f, decimals) if not (f != f) else None  # NaN guard
        except (TypeError, ValueError):
            return None

    def _last(series):
        """Obtiene el último valor de una serie (Indicator o pd.Series)."""
        if series is None:
            return None
        try:
            return _safe_float(series.iloc[-1])
        except Exception:
            try:
                return _safe_float(series[-1])
            except Exception:
                return None

    indicadores = {}

    # --- EMA ---
    ema_fast = _last(getattr(strategy_self, 'ema_fast_series', None))
    ema_slow = _last(getattr(strategy_self, 'ema_slow_series', None))
    if ema_fast is not None or ema_slow is not None:
        indicadores['EMA'] = {
            'fast': ema_fast,
            'slow': ema_slow,
            'periodo_fast': getattr(strategy_self, 'ema_fast_period', None),
            'periodo_slow': getattr(strategy_self, 'ema_slow_period', None),
        }

    # --- RSI ---
    if getattr(strategy_self, 'rsi', False):
        rsi_val = _last(getattr(strategy_self, 'rsi_ind', None))
        indicadores['RSI'] = {
            'valor': rsi_val,
            'limite_min': _safe_float(getattr(strategy_self, 'rsi_low_level', None)),
            'limite_max': _safe_float(getattr(strategy_self, 'rsi_high_level', None)),
            'umbral_fuerza': _safe_float(getattr(strategy_self, 'rsi_strength_threshold', None)),
        }

    # --- MACD ---
    if getattr(strategy_self, 'macd', False):
        indicadores['MACD'] = {
            'linea': _last(getattr(strategy_self, 'macd_line', None)),
            'signal': _last(getattr(strategy_self, 'macd_signal_line', None)),
            'hist': _last(getattr(strategy_self, 'macd_hist', None)),
        }

    # --- Stochastic (Fast / Mid / Slow) ---
    for prefix, k_attr, d_attr, level_attr in [
        ('stoch_fast', 'stoch_k_fast', 'stoch_d_fast', 'stoch_fast_low_level'),
        ('stoch_mid',  'stoch_k_mid',  'stoch_d_mid',  'stoch_mid_low_level'),
        ('stoch_slow', 'stoch_k_slow', 'stoch_d_slow', 'stoch_slow_low_level'),
    ]:
        if getattr(strategy_self, prefix, False):
            indicadores[prefix] = {
                'k': _last(getattr(strategy_self, k_attr, None)),
                'd': _last(getattr(strategy_self, d_attr, None)),
                'nivel_sobreventa': _safe_float(getattr(strategy_self, level_attr, None)),
            }

    # --- Bollinger Bands ---
    if getattr(strategy_self, 'bb_active', False):
        indicadores['BB'] = {
            'upper': _last(getattr(strategy_self, 'bb_upper_band_series', None)),
            'lower': _last(getattr(strategy_self, 'bb_lower_band_series', None)),
            'mid':   _last(getattr(strategy_self, 'bb_mid_band_series', None)),
            'window': getattr(strategy_self, 'bb_window', None),
            'num_std': _safe_float(getattr(strategy_self, 'bb_num_std', None)),
        }

    if _as_bool(getattr(strategy_self, 'momentum_active', False)):
        a, b = _momentum_window(strategy_self)
        def finite_at(series, offset):
            return float(series[-offset]) if len(series) >= offset and np.isfinite(series[-offset]) else None
        x, y = finite_at(a, 1), finite_at(b, 1)
        p, q = finite_at(a, 2), finite_at(b, 2)
        indicadores['Momentum'] = {
            'valor': x, 'ema': y,
            'diferencia': x-y if x is not None and y is not None else None,
            'variacion': x-p if x is not None and p is not None else None,
            'ema_variacion': y-q if y is not None and q is not None else None,
            'periodo': strategy_self.momentum_period,
            'periodo_ema': strategy_self.momentum_ema_period,
            'fecha_referencia': str(strategy_self.data.index[-1]),
        }

    # --- Precio de cierre y Stop Loss ---
    context = {
        'trigger': list(trigger_indicators.keys())[0] if trigger_indicators else None,
        'precio_close': _safe_float(precio_close),
        'stop_loss': _safe_float(stop_loss),
        'indicadores': indicadores,
    }
    return json.dumps(context, ensure_ascii=False)


def _log_trade_action_sl_update(strategy_self: 'StrategySelf', old_sl: float, new_sl: float, source: str) -> None:
    """
    Función auxiliar para registrar la actualización del Stop Loss dinámico (Trailing Stop) 
    en el diario de contexto de la estrategia.

    Parameters
    ----------
    strategy_self : StrategySelf
        Instancia de la clase System (Strategy) del backtest.
    old_sl : float
        Valor anterior del Stop Loss antes de la actualización.
    new_sl : float
        Nuevo valor (mayor) del Stop Loss después de la actualización.
        
    Returns
    -------
    None
    """
    context = json.loads(_build_signal_context(
        strategy_self, trigger_indicators={'stop_update': source},
        precio_close=strategy_self.data.Close[-1], stop_loss=new_sl,
    ))
    context.update(stop_anterior=float(old_sl) if old_sl is not None else None,
                   stop_loss=float(new_sl), stop_source=source)
    strategy_self._execution_journal.record_stop_update(strategy_self, {
        "Symbol": strategy_self.ticker,
        "Fecha": strategy_self.data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
        "Stop_Loss_Inicial": round(old_sl, 2) if old_sl is not None else "N/A",
        "Descripcion": f"Actualizacion StopLoss ({source})",
        "Nuevo_SL": round(new_sl, 2),
        "Signal_Context": json.dumps(context, ensure_ascii=False),
    }, native_stop=new_sl, source=source)


# ----------------------------------------------------------------------
# --- CÁLCULO DE ESTADOS DE INDICADORES (FUNCIÓN CENTRALIZADA Y DELEGADA) ---
# ----------------------------------------------------------------------

def _actualizar_estados_indicadores(strategy_self: 'StrategySelf') -> None:
    """
    Función crucial que se ejecuta en cada ciclo de next(). Delega el cálculo y 
    actualización de los estados dinámicos (`_STATE`) a los módulos de indicadores.

    Este proceso centralizado asegura que todos los estados se calculen antes de 
    la toma de decisiones de compra o venta en el mismo ciclo (barra de precio).

    Parameters
    ----------
    strategy_self : StrategySelf
        Instancia de la clase System (Strategy).
        
    Returns
    -------
    None
    """
    
    # 1. EMA
    update_ema_state(strategy_self, verificar_estado_indicador)
    
    # 2. RSI
    if strategy_self.rsi:
        update_rsi_state(strategy_self, verificar_estado_indicador)

    # 3. MACD
    if strategy_self.macd:
        update_macd_state(strategy_self, verificar_estado_indicador)

    # 4. Margen de Seguridad (MoS)
    if strategy_self.margen_seguridad_active:
        update_mos_state(strategy_self, verificar_estado_indicador)

    # 5. Stochastic (Fast, Mid, Slow) - Usando la función genérica
    if strategy_self.stoch_fast:
        update_oscillator_state(strategy_self, 'stoch_fast', strategy_self.stoch_k_fast, verificar_estado_indicador)
        
    if strategy_self.stoch_mid:
        update_oscillator_state(strategy_self, 'stoch_mid', strategy_self.stoch_k_mid, verificar_estado_indicador)

    if strategy_self.stoch_slow:
        update_oscillator_state(strategy_self, 'stoch_slow', strategy_self.stoch_k_slow, verificar_estado_indicador)

    # 6. VOLUMEN
    if strategy_self.volume_active:
        update_volume_state(strategy_self, verificar_estado_indicador)
        
    # 🟢 7. BOLLINGER BANDS (BB)
    if strategy_self.bb_active:
        update_bb_state(strategy_self, verificar_estado_indicador)


# ----------------------------------------------------------------------
def _abrir_posicion_inicial_diagnostico(strategy_self):
    '''Orden inicial excepcional: sin señales ni filtros de compra.

    Se solicita una sola vez por instancia/activo, al primer next() operable.
    backtesting.py determina el precio real de ejecucion segun su configuracion.
    Se conserva Tipo=COMPRA para el historial y la etiqueta va en Descripcion.
    '''
    strategy_self._posicion_inicial_intentada = True
    strategy_self.max_price = strategy_self.data.Close[-1]
    strategy_self.my_stop_loss = strategy_self.max_price * (
        1 - strategy_self.stoploss_percentage_below_close
    )
    strategy_self._execution_journal.request_entry(strategy_self, {
        "Symbol": strategy_self.ticker,
        "Descripcion": "POSICION_INICIAL (diagnostico; sin señales ni filtros de compra)",
        "Fecha": strategy_self.data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
        "Stop_Loss_Inicial": round(strategy_self.my_stop_loss, 2),
        "Signal_Context": _build_signal_context(
            strategy_self,
            trigger_indicators={"POSICION_INICIAL": "Sin señales ni filtros de compra"},
            precio_close=strategy_self.data.Close[-1],
            stop_loss=strategy_self.my_stop_loss,
        ),
    })


# --- LÓGICA DE APERTURA (COMPRA) ---
# ----------------------------------------------------------------------

def check_buy_signal(strategy_self: 'StrategySelf') -> None:
    """
    Revisa las condiciones de COMPRA combinando todos los filtros activos (AND y OR).

    Esta es la función principal de entrada que orquesta la lógica:
    1. Calcula/actualiza los estados de todos los indicadores.
    2. Evalúa las señales de entrada (lógica OR entre indicadores).
    3. Aplica los filtros globales excluyentes (lógica AND).
    4. Ejecuta la compra y establece el Stop Loss inicial si la señal es válida.

    Parameters
    ----------
    strategy_self : StrategySelf
        Instancia de la clase System (Strategy).

    Returns
    -------
    None
        La función ejecuta la orden de compra si las condiciones se cumplen 
        (a través de `strategy_self.buy()`).
    """
    if strategy_self.position:
        # Ya hay una posición abierta, no hay señal de compra.
        return 

    # La entrada de diagnostico precede intencionadamente a TODOS los filtros.
    # Se ejecuta una unica vez al primer next() operable de cada activo.
    if (_as_bool(getattr(strategy_self, 'posicion_inicial_diagnostico', False))
            and not getattr(strategy_self, '_posicion_inicial_intentada', False)):
        _abrir_posicion_inicial_diagnostico(strategy_self)
        return

    # 1. CALCULAR Y ACTUALIZAR ESTADOS
    _actualizar_estados_indicadores(strategy_self)

    # DEBUG: Log de estados de indicadores (útil para diagnosticar por qué no hay trades)
    try:
        # Protector para obtener último valor compatible con backtesting._Indicator
        rsi_val = None
        try:
            rsi_val = getattr(strategy_self, 'rsi_ind', None)
            if rsi_val is not None:
                try:
                    rsi_val = rsi_val.iloc[-1]
                except Exception:
                    rsi_val = rsi_val[-1]
        except Exception:
            rsi_val = None
        logger.debug(f"DEBUG STATES | Ticker={getattr(strategy_self,'ticker', 'UNK')} | RSI_active={getattr(strategy_self,'rsi', False)} | RSI_minimo_FLAG={getattr(strategy_self,'rsi_minimo', False)} | RSI_minimo_STATE={getattr(strategy_self,'rsi_minimo_STATE', False)} | RSI_actual={rsi_val}")
    except Exception:
        logger.debug("DEBUG STATES | could not print RSI values")

    # Condición principal de compra: se activa con OR entre señales fuertes
    condicion_base_tecnica = False
    technical_reasons = {} 
        
    # ----------------------------------------------------------------------
    # --- 1. FILTROS DE SEÑAL (Lógica OR) ---
    # ----------------------------------------------------------------------

    # Delegación de chequeos de compra (OR Lógica)
    condicion_base_tecnica, log_reason_ema = check_ema_buy_signal(strategy_self, condicion_base_tecnica)
    if log_reason_ema: technical_reasons['EMA'] = log_reason_ema

    if strategy_self.rsi:
        condicion_base_tecnica, log_reason_rsi = check_rsi_buy_signal(strategy_self, condicion_base_tecnica)
        if log_reason_rsi: technical_reasons['RSI'] = log_reason_rsi

    if strategy_self.macd:
        condicion_base_tecnica, log_reason_macd = check_macd_buy_signal(strategy_self, condicion_base_tecnica)
        if log_reason_macd: technical_reasons['MACD'] = log_reason_macd

    # STOCHASTIC (Manejo de Fast/Mid/Slow con OR prioritario)
    log_reason_stoch = None
    # Prioridad: Fast > Mid > Slow
    if strategy_self.stoch_fast:
        stoch_buy, reason = check_oscillator_buy_signal(strategy_self, 'stoch_fast', strategy_self.stoch_k_fast, strategy_self.stoch_d_fast, strategy_self.stoch_fast_low_level)
        if stoch_buy:
            condicion_base_tecnica = True
            log_reason_stoch = reason
    
    if strategy_self.stoch_mid and log_reason_stoch is None:
        stoch_buy, reason = check_oscillator_buy_signal(strategy_self, 'stoch_mid', strategy_self.stoch_k_mid, strategy_self.stoch_d_mid, strategy_self.stoch_mid_low_level)
        if stoch_buy:
            condicion_base_tecnica = True
            log_reason_stoch = reason

    if strategy_self.stoch_slow and log_reason_stoch is None:
        stoch_buy, reason = check_oscillator_buy_signal(strategy_self, 'stoch_slow', strategy_self.stoch_k_slow, strategy_self.stoch_d_slow, strategy_self.stoch_slow_low_level)
        if stoch_buy:
            condicion_base_tecnica = True
            log_reason_stoch = reason
            
    if log_reason_stoch: technical_reasons['Stoch'] = log_reason_stoch

    # BOLLINGER BANDS (BB)
    if getattr(strategy_self, 'bb_active', False):
        condicion_base_tecnica, log_reason_bb = check_bb_buy_signal(
            strategy_self,
            condicion_base_tecnica,
        )
        if log_reason_bb:
            technical_reasons['BB'] = log_reason_bb


    mom_buy, mom_reason = _momentum_signal(strategy_self, 'buy')
    if mom_buy:
        condicion_base_tecnica = True
        technical_reasons['Momentum'] = mom_reason

    # ----------------------------------------------------------------------
    # --- 2. FILTRO GLOBAL EMA LENTA (Condición AND) ---
    # ----------------------------------------------------------------------
    
    # Este filtro puede anular una señal de compra si la tendencia es muy desfavorable.
    condicion_base_tecnica = apply_ema_global_filter(strategy_self, condicion_base_tecnica)

    # ----------------------------------------------------------------------
    # --- 3. VERIFICACIÓN DE MODO BUY & HOLD (Compra sin filtros técnicos) ---
    # ----------------------------------------------------------------------
    # Solo las vías técnicas de COMPRA activas desplazan el fallback B&H.
    # Un MACD habilitado para cálculo, pero con Compra = Ninguna, no lo bloquea.
    indicadores_tecnicos_activos = _has_technical_buy_signals_enabled(strategy_self)
    if not condicion_base_tecnica:
        # Lógica Buy & Hold: Compra si no hay señales activas PERO la tendencia de la EMA Lenta es favorable.
        if not indicadores_tecnicos_activos:
            condicion_base_tecnica = strategy_self.ema_slow_minimo_STATE or strategy_self.ema_slow_ascendente_STATE
            if condicion_base_tecnica:
                technical_reasons['B&H'] = "B&H Mínimo"

    if not _momentum_global_permits(strategy_self):
        return

    # ----------------------------------------------------------------------
    # --- 4. FILTRO GLOBAL RSI FUERZA PURA (Condición AND) ---
    # ----------------------------------------------------------------------
    
    # Bloquea compras si RSI está por debajo del umbral de fuerza (calidad insuficiente).
    # Se aplica DESPUÉS de B&H para que el umbral afecte también a señales Buy & Hold.
    # Solo aplica si RSI tiene datos válidos
    try:
        if strategy_self.rsi and hasattr(strategy_self, 'rsi_ind') and strategy_self.rsi_ind is not None:
            if not apply_rsi_global_filter(strategy_self):
                condicion_base_tecnica = False
    except Exception:
        # Error en filtro RSI: ignorar y continuar sin filtro
        pass

    # ----------------------------------------------------------------------
    # --- 5. FILTRO DE VOLATILIDAD POR ATR (Condición AND) ---
    # ----------------------------------------------------------------------
    atr_permit, atr_log_reason = apply_atr_range_filter(strategy_self)
    
    if not atr_permit:
        # ATR fuera de rango permitido, abortamos la señal de compra
        return
    
    if atr_log_reason:
        technical_reasons['ATR'] = atr_log_reason

    # ----------------------------------------------------------------------
    # --- 6. FILTRO DE VOLUMEN (Condición AND Excluyente) ---
    # ----------------------------------------------------------------------
    volume_condition_met, volume_log_reason = apply_volume_filter(strategy_self)
    
    if not volume_condition_met:
        # Falla el filtro de volumen, abortamos la señal de compra
        return
    
    if volume_log_reason: technical_reasons['Volume'] = volume_log_reason 

    # ----------------------------------------------------------------------
    # --- 7. FILTRO FUNDAMENTAL (Margen de Seguridad - Condición AND) ---
    # ----------------------------------------------------------------------
    cond_mos_valida, mos_log_reason = apply_mos_filter(strategy_self)

    # Si MoS está activo y no es válido, salimos de la función de compra
    if strategy_self.margen_seguridad_active and not cond_mos_valida:
        return
    
    # ----------------------------------------------------------------------
    # --- 8. DECISIÓN FINAL DE COMPRA ---
    # ----------------------------------------------------------------------
    
    # Compra si: (Señal Técnica Fuerte) AND (Condición Fundamental Válida)
    if condicion_base_tecnica and cond_mos_valida:
        
        # DEBUG: Log RSI en el momento de la compra
        if hasattr(strategy_self, 'rsi_ind') and strategy_self.rsi_ind is not None:
            try:
                from trading_engine.indicators.Filtro_RSI import _last_value
                rsi_valor = _last_value(strategy_self.rsi_ind)
                umbral_rsi = getattr(strategy_self, 'rsi_strength_threshold', 'N/A')
                fecha = strategy_self.data.index[-1] if hasattr(strategy_self.data, 'index') else 'N/A'
                # print(f"🔵 COMPRA EJECUTADA [{fecha}]: RSI={rsi_valor:.2f}, Umbral={umbral_rsi}, Señales={list(technical_reasons.keys())}")
            except Exception as e:
                print(f"Error en debug compra: {e}")
        
        # Inicializa el precio máximo para el Trailing Stop Loss
        strategy_self.max_price = strategy_self.data.Close[-1]
        
        # Calcula el Stop Loss inicial
        strategy_self.my_stop_loss = strategy_self.max_price * (1 - strategy_self.stoploss_percentage_below_close)

        # 🌟 REGISTRO DE COMPRA DETALLADO 🌟
        log_parts = []

        # --- 1. Razones Técnicas ---
        if technical_reasons:
            clean_reasons = [v for k, v in technical_reasons.items() if v]
            log_parts.append("Tecnica: " + " & ".join(clean_reasons))

        # --- 2. Razón Fundamental (MOS) ---
        if mos_log_reason:
            log_parts.append(mos_log_reason)

        # Compilar la descripción final
        descripcion_compra = " | ".join(log_parts) if log_parts else ""
        
        # Solicitud de compra: solo se conserva el contexto de la senal.
        strategy_self._execution_journal.request_entry(strategy_self, {
            "Symbol": strategy_self.ticker,
            "Descripcion": descripcion_compra,
            "Fecha": strategy_self.data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
            "Stop_Loss_Inicial": round(strategy_self.my_stop_loss, 2),
            "Signal_Context": _build_signal_context(
                strategy_self,
                trigger_indicators=technical_reasons,
                precio_close=strategy_self.data.Close[-1],
                stop_loss=strategy_self.my_stop_loss,
            ),
        })

# ----------------------------------------------------------------------
# --- LÓGICA DE CIERRE (VENTA) ---
# ----------------------------------------------------------------------

def manage_existing_position(strategy_self: 'StrategySelf') -> None:
    """
    Gestiona el cierre de la posición (cierre técnico o stop-loss dinámico/Trailing Stop).

    Esta es la función principal de salida que orquesta la lógica:
    1. Calcula/actualiza los estados de los indicadores.
    2. Evalúa las señales de cierre técnico (lógica OR entre indicadores).
    3. Si no hay cierre técnico, gestiona el Stop Loss dinámico (Trailing SL).
    4. Ejecuta el cierre por Stop Loss si el precio cae por debajo del límite.

    Parameters
    ----------
    strategy_self : StrategySelf
        Instancia de la clase System (Strategy) con la posición abierta.

    Returns
    -------
    None
        La función ejecuta la orden de venta (cierre) a través de `strategy_self.position.close()` 
        si se cumplen las condiciones de salida o Stop Loss.
    """
    if not strategy_self.position:
        return 
        
    # 1. CALCULAR Y ACTUALIZAR ESTADOS
    _actualizar_estados_indicadores(strategy_self)


    final_stop_loss = strategy_self.my_stop_loss

    close_position = False
    descripcion_cierre = "N/A"

    
    # Lógica de Control: Solo ejecuta cierre técnico si hay indicadores activos.
    macd_tiene_senal_venta = _macd_has_sell_signal_enabled(strategy_self)
    indicadores_tecnicos_activos = (
        int(getattr(strategy_self, 'ema_config_version', 1) or 1) in (2, 3) or
        strategy_self.ema_cruce_signal or
        (getattr(strategy_self, 'ema_slow_minimo', False) or getattr(strategy_self, 'ema_slow_maximo', False) or getattr(strategy_self, 'ema_slow_ascendente', False) or getattr(strategy_self, 'ema_slow_descendente', False)) or
        strategy_self.rsi or
        macd_tiene_senal_venta or
        _stoch_has_sell_signal_enabled(strategy_self, 'stoch_fast') or
        _stoch_has_sell_signal_enabled(strategy_self, 'stoch_mid') or
        _stoch_has_sell_signal_enabled(strategy_self, 'stoch_slow') or
        strategy_self.bb_active # 🟢 Añadido BB
    )

    if indicadores_tecnicos_activos:
        # ----------------------------------------------------------------------
        # --- LÓGICA DE CIERRE TÉCNICO (OR entre señales de VENTA) ---
        # ----------------------------------------------------------------------
        
        # 1. Filtro de Tendencia (EMA Lenta)
        close_position_ema, desc_ema = check_ema_sell_signal(strategy_self)
        if close_position_ema:
            close_position = True
            descripcion_cierre = desc_ema

        # 2. RSI (Solo si no hay señal anterior)
        if not close_position:
            close_position_rsi, desc_rsi = check_rsi_sell_signal(strategy_self)
            if close_position_rsi:
                close_position = True
                descripcion_cierre = desc_rsi

        # 3. MACD (Solo si no hay señal anterior)
        if not close_position:
            close_position_macd, desc_macd = check_macd_sell_signal(strategy_self)
            if close_position_macd:
                close_position = True
                descripcion_cierre = desc_macd

        # 4. ESTOCÁSTICOS
        # Prioridad de evaluación: Fast > Mid > Slow.
        if not close_position and _stoch_has_sell_signal_enabled(strategy_self, 'stoch_fast'):
            close_position_stoch_fast, desc_stoch_fast = check_oscillator_sell_signal(
                strategy_self,
                'stoch_fast',
            )
            if close_position_stoch_fast:
                close_position = True
                descripcion_cierre = desc_stoch_fast

        if not close_position and _stoch_has_sell_signal_enabled(strategy_self, 'stoch_mid'):
            close_position_stoch_mid, desc_stoch_mid = check_oscillator_sell_signal(
                strategy_self,
                'stoch_mid',
            )
            if close_position_stoch_mid:
                close_position = True
                descripcion_cierre = desc_stoch_mid

        if not close_position and _stoch_has_sell_signal_enabled(strategy_self, 'stoch_slow'):
            close_position_stoch_slow, desc_stoch_slow = check_oscillator_sell_signal(
                strategy_self,
                'stoch_slow',
            )
            if close_position_stoch_slow:
                close_position = True
                descripcion_cierre = desc_stoch_slow

            
        # 🟢 5. BOLLINGER BANDS (BB) (Solo si no hay señal anterior)
        if not close_position:
            close_position_bb, desc_bb = check_bb_sell_signal(strategy_self)
            if close_position_bb:
                close_position = True
                descripcion_cierre = desc_bb
            
    if not close_position:
        mom_sell, mom_reason = _momentum_signal(strategy_self, 'sell')
        if mom_sell:
            close_position = True
            descripcion_cierre = mom_reason

    # ----------------------------------------------------------------------
    # --- CIERRE Y REGISTRO TÉCNICO ---
    # ----------------------------------------------------------------------

    if close_position:
        # La orden de cierre no es una ejecucion; el broker la confirma.
        strategy_self._execution_journal.request_exit(strategy_self, {
            "Symbol": strategy_self.ticker,
            "Descripcion": descripcion_cierre,
            "Fecha": strategy_self.data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
            "Stop_Loss_Inicial": round(final_stop_loss, 2) if final_stop_loss is not None else "N/A",
            "Signal_Context": _build_signal_context(
                strategy_self,
                trigger_indicators={('Momentum' if descripcion_cierre.startswith('Momentum: ') else 'cierre_tecnico'): descripcion_cierre},
                precio_close=strategy_self.data.Close[-1],
                stop_loss=final_stop_loss,
            ),
        })
        return
        
    # ----------------------------------------------------------------------
    # --- GESTIÓN DE STOP LOSS DINÁMICO (Trailing Stop) ---
    # ----------------------------------------------------------------------
    
    # 1. Actualiza el máximo de referencia.
    #    _trailing_ref == "high"  → High/Close (referencia intraday, el máximo histórico)
    #    _trailing_ref == "close" → Close/Close (solo cierres, más conservador)
    _ref_val = (strategy_self.data.High[-1]
                if _trailing_ref == 'high'
                else strategy_self.data.Close[-1])
    strategy_self.max_price = max(strategy_self.max_price, _ref_val)
    

    # 2. Calcular el nuevo SL basado en el máximo, usando trailing dinámico por RSI si está configurado
    # Guardamos el origen del stop para trazabilidad en el log de venta.
    stop_source = "TrailingBase"
    trailing_pct = strategy_self.stoploss_percentage_below_close
    rsi_val = None
    try:
        rsi_ind = getattr(strategy_self, 'rsi_ind', None)
        if rsi_ind is not None:
            try:
                rsi_val = rsi_ind.iloc[-1]
            except Exception:
                rsi_val = rsi_ind[-1]
    except Exception:
        rsi_val = None

    rsi_trailing_limit = getattr(strategy_self, 'rsi_trailing_limit', None)
    trailing_pct_below = getattr(strategy_self, 'trailing_pct_below', None)
    trailing_pct_above = getattr(strategy_self, 'trailing_pct_above', None)
    rsi_enabled = _as_bool(getattr(strategy_self, 'rsi', False))

    # El trailing por RSI solo aplica si RSI está activado explícitamente.
    if rsi_enabled and rsi_val is not None and rsi_trailing_limit is not None:
        if trailing_pct_below is not None and rsi_val <= rsi_trailing_limit:
            trailing_pct = trailing_pct_below / 100.0 if trailing_pct_below > 1 else trailing_pct_below
            stop_source = "TrailingRSI<=Limite"
        elif trailing_pct_above is not None and rsi_val > rsi_trailing_limit:
            trailing_pct = trailing_pct_above / 100.0 if trailing_pct_above > 1 else trailing_pct_above
            stop_source = "TrailingRSI>Limite"

    new_stop_loss = strategy_self.max_price * (1 - trailing_pct)

    # 2a. Break-Even (opcional): proteccion de capital inicial.
    #     El porcentaje define la perdida maxima tolerada desde el precio de entrada.
    #     Ejemplo: pct=0.03 y entry=100 -> suelo BE=97 en todo momento.
    if getattr(strategy_self, 'breakeven_enabled', False):
        try:
            trade_obj = strategy_self.trades[-1] if strategy_self.trades else None
            entry_price = trade_obj.entry_price if trade_obj and trade_obj.entry_price is not None else None
            trigger_pct = getattr(strategy_self, 'breakeven_trigger_pct', None)

            if entry_price is not None and trigger_pct is not None:
                trigger_pct = float(trigger_pct)
                trigger_pct = trigger_pct / 100.0 if trigger_pct > 1 else trigger_pct
                if trigger_pct >= 0:
                    be_floor = entry_price * (1 - trigger_pct)
                    if be_floor > new_stop_loss:
                        new_stop_loss = be_floor
                        stop_source = "BreakEven"
        except Exception:
            pass

    # 2b. Stop Loss por Swing (opcional)
    if getattr(strategy_self, 'stoploss_swing_enabled', False):
        try:
            lookback = int(getattr(strategy_self, 'stoploss_swing_lookback', 10))
            buffer_abs = float(getattr(strategy_self, 'stoploss_swing_buffer', 1.0))
            if lookback < 1:
                lookback = 1
            if len(strategy_self.data.Low) >= 1:
                lookback = min(lookback, len(strategy_self.data.Low))
                swing_low = min(strategy_self.data.Low[-lookback:])
                swing_stop = swing_low - buffer_abs
                # Usar el stop mas restrictivo (mas alto)
                if swing_stop > new_stop_loss:
                    new_stop_loss = swing_stop
                    stop_source = "Swing"
        except Exception:
            pass

    # 3. Actualiza el SL solo si ha subido (Trailing).
    # El broker ya ha comprobado el stop anterior contra la vela actual.
    if getattr(strategy_self, 'native_stop_enabled', False):
        if strategy_self.my_stop_loss is None or new_stop_loss > strategy_self.my_stop_loss:
            old_stop_loss = strategy_self.my_stop_loss
            if new_stop_loss >= strategy_self.data.Close[-1]:
                # Un nuevo stop ya alcanzado al calcularlo no puede ejecutarse
                # retroactivamente ni instalarse por encima del mercado. Se
                # solicita una salida a mercado y se mantiene el stop anterior.
                context = json.loads(_build_signal_context(
                    strategy_self, trigger_indicators={'proteccion_cierre': stop_source},
                    precio_close=strategy_self.data.Close[-1], stop_loss=old_stop_loss,
                ))
                context['stop_propuesto'] = float(new_stop_loss)
                context['stop_source'] = stop_source
                strategy_self._execution_journal.request_exit(strategy_self, {
                    "Symbol": strategy_self.ticker,
                    "Descripcion": f"Proteccion calculada al cierre ({stop_source})",
                    "Fecha": strategy_self.data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
                    "Stop_Loss_Inicial": round(old_stop_loss, 2) if old_stop_loss is not None else "N/A",
                    "Signal_Context": json.dumps(context, ensure_ascii=False),
                })
                return
            _log_trade_action_sl_update(strategy_self, old_stop_loss, new_stop_loss, stop_source)
            strategy_self.my_stop_loss = new_stop_loss
        return  # No usar Close para simular una ejecucion de un stop nativo.

    # Compatibilidad de los usos directos antiguos de System sin stop nativo.
    if strategy_self.my_stop_loss is None or new_stop_loss > strategy_self.my_stop_loss:
        strategy_self.my_stop_loss = new_stop_loss

    # 4. Cierre por Stop Loss (regla Close heredada).
    if strategy_self.my_stop_loss is not None and strategy_self.data.Close[-1] < strategy_self.my_stop_loss:
        stop_used = strategy_self.my_stop_loss
        strategy_self._execution_journal.request_exit(strategy_self, {
            "Symbol": strategy_self.ticker,
            "Descripcion": f"StopLoss ({stop_source})",
            "Fecha": strategy_self.data.index[-1].strftime('%Y-%m-%d %H:%M:%S'),
            "Stop_Loss_Inicial": round(stop_used, 2),
            "Signal_Context": _build_signal_context(
                strategy_self,
                trigger_indicators={'stop_loss': stop_source},
                precio_close=strategy_self.data.Close[-1],
                stop_loss=stop_used,
            ),
        })
    else:
        # Registro por qué no se compró (debug) — protegido contra variables no definidas
        try:
            cbt = locals().get('condicion_base_tecnica', None)
            cmv = locals().get('cond_mos_valida', None)
            tre = locals().get('technical_reasons', None)
            logger.debug(f"NO BUY | Ticker={getattr(strategy_self,'ticker','UNK')} | condicion_base_tecnica={cbt} | cond_mos_valida={cmv} | technical_reasons={tre}")
        except Exception:
            logger.debug("NO BUY | Ticker=%s | debug values unavailable", getattr(strategy_self,'ticker','UNK'))