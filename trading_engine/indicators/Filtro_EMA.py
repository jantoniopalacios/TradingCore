"""
Módulo para la lógica de la Media Móvil Exponencial (EMA).

Contiene funciones delegadas para la actualización del estado dinámico (ascendente/descendente/mínimo/máximo) 
de la EMA Lenta, y la generación de señales de compra/venta basadas en cruces y tendencia.


"""

from backtesting.lib import crossover
from typing import TYPE_CHECKING, Callable, Tuple, Optional
import math

if TYPE_CHECKING:
    # Usamos StrategySelf para tipado sin crear una dependencia circular de importación
    from estrategia_system import System as StrategySelf 
    
    # Definición de tipo para la función de verificación de estado
    CheckStateFunc = Callable[[pd.Series], dict]


# ----------------------------------------------------------------------
# EMA v2: condiciones independientes de compra y venta, AND sin memoria.
# Nunca se aplica a configuraciones heredadas (sin version 2).
# ----------------------------------------------------------------------
EMA_V2_BOOLEAN_CONDITIONS = (
    'cross_up', 'cross_down',
    'fast_ascending', 'fast_descending', 'slow_ascending', 'slow_descending',
    'fast_minimum', 'fast_maximum', 'slow_minimum', 'slow_maximum',
    'fast_above_slow', 'fast_below_slow',
    'spread_signed_min', 'spread_signed_max',
    'spread_absolute_min', 'spread_absolute_max',
    'distance_approaching', 'distance_diverging',
)
EMA_V2_VALUE_CONDITIONS = {
    'spread_signed_min', 'spread_signed_max',
    'spread_absolute_min', 'spread_absolute_max',
}
EMA_V2_DEFAULTS = {'lookback': 1, 'confirmation_bars': 1,
                   'minimum_change_pp': 0.0, 'change_mode': 'cumulative'}


def _ema_v2(strategy_self):
    try:
        return int(getattr(strategy_self, 'ema_config_version', 0)) in (2, 3)
    except (TypeError, ValueError):
        return False


def _ema_v2_number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (ValueError, TypeError, OverflowError):
        return None


def _ema_v2_series(series):
    if series is None:
        return []
    try:
        return [_ema_v2_number(value) for value in series]
    except (TypeError, ValueError):
        return []


def _ema_v2_evaluate(strategy_self, side):
    """Devuelve (señal, motivo); entradas incompletas nunca generan señal.

    Todos los cálculos solo usan las velas disponibles hasta el instante actual.
    Un cruce no queda pendiente. Los extremos requieren tres velas y detectan
    el cambio de pendiente en la vela actual (sin mirar hacia el futuro).
    """
    config = getattr(strategy_self, f'ema_{side}', None)
    if not isinstance(config, dict):
        return False, None
    version = int(getattr(strategy_self, 'ema_config_version', 1) or 1)
    active = {name: config[name] for name in EMA_V2_BOOLEAN_CONDITIONS
              if config.get(name) is True or
              (isinstance(config.get(name), dict) and config[name].get('enabled') is True)}
    if not active:
        return False, None

    fast = _ema_v2_series(getattr(strategy_self, 'ema_fast_series', None))
    slow = _ema_v2_series(getattr(strategy_self, 'ema_slow_series', None))
    lookback = config.get('lookback', 1)
    bars = config.get('confirmation_bars', 1)
    change_pp = _ema_v2_number(config.get('minimum_change_pp', 0))
    mode = config.get('change_mode', 'cumulative')
    try:
        if isinstance(lookback, bool) or isinstance(bars, bool):
            return False, None
        lookback, bars = int(lookback), int(bars)
    except (ValueError, TypeError, OverflowError):
        return False, None
    if lookback < 1 or bars < 1 or change_pp is None or change_pp < 0 or mode not in ('cumulative', 'per_bar'):
        return False, None

    def points(serie, *indices):
        if any(len(serie) < -index for index in indices):
            return None
        values = [serie[index] for index in indices]
        return values if all(value is not None for value in values) else None

    def trend(serie, ascend):
        if mode == 'per_bar':
            for i in range(bars):
                pair = points(serie, -1-i, -1-i-lookback)
                if pair is None:
                    return False
                current, prior = pair
                if (current - prior) * (1 if ascend else -1) <= 0:
                    return False
                if prior == 0 or 100 * abs(current - prior)/abs(prior) < change_pp:
                    return False
            return True
        pair = points(serie, -1, -1-lookback*bars)
        if pair is None:
            return False
        current, prior = pair
        # Validar cada transición; el umbral acumulado aplica al intervalo total.
        for i in range(bars):
            segment = points(serie, -1-i*lookback, -1-(i+1)*lookback)
            if segment is None or (segment[0]-segment[1])*(1 if ascend else -1) <= 0:
                return False
        return prior != 0 and 100*abs(current-prior)/abs(prior) >= change_pp

    def extremum(serie, minimum):
        triplet = points(serie, -3, -2, -1)
        if triplet is None:
            return False
        a,b,c = triplet
        return a > b < c if minimum else a < b > c

    def cross(up):
        fs = points(fast, -2, -1)
        ss = points(slow, -2, -1)
        if fs is None or ss is None:
            return False
        return (fs[0] <= ss[0] and fs[1] > ss[1]) if up else (fs[0] >= ss[0] and fs[1] < ss[1])

    def spread(absolute=False):
        values_fast = points(fast, -1)
        values_slow = points(slow, -1)
        if values_fast is None or values_slow is None or values_slow[0] == 0:
            return None
        difference = 100*(values_fast[0]-values_slow[0])/abs(values_slow[0])
        return abs(difference) if absolute else difference

    def distance_series():
        if len(fast) != len(slow):
            return []
        if any(f is None or s is None or s == 0 for f,s in zip(fast, slow)):
            # Conservamos los huecos para que nunca se tome una vela inexistente.
            return [None if f is None or s is None or s == 0 else 100*abs(f-s)/abs(s)
                    for f,s in zip(fast,slow)]
        return [100*abs(f-s)/abs(s) for f,s in zip(fast,slow)]

    def distance_trend(approaching):
        dist = distance_series()
        sign = -1 if approaching else 1
        for i in range(bars):
            vals = points(dist, -1-i*lookback, -1-(i+1)*lookback)
            if vals is None or sign*(vals[0]-vals[1]) <= 0:
                return False
            if mode == 'per_bar' and sign*(vals[0]-vals[1]) < change_pp:
                return False
        if mode == 'cumulative':
            vals = points(dist, -1, -1-bars*lookback)
            return vals is not None and sign*(vals[0]-vals[1]) >= change_pp
        return True

    conditions = {
        'cross_up': lambda: cross(True), 'cross_down': lambda: cross(False),
        'fast_ascending': lambda: trend(fast, True),
        'fast_descending': lambda: trend(fast, False),
        'slow_ascending': lambda: trend(slow, True),
        'slow_descending': lambda: trend(slow, False),
        'fast_minimum': lambda: extremum(fast, True),
        'fast_maximum': lambda: extremum(fast, False),
        'slow_minimum': lambda: extremum(slow, True),
        'slow_maximum': lambda: extremum(slow, False),
        'fast_above_slow': lambda: spread() is not None and spread() > 0,
        'fast_below_slow': lambda: spread() is not None and spread() < 0,
        'distance_approaching': lambda: distance_trend(True),
        'distance_diverging': lambda: distance_trend(False),
    }
    reasons = []
    matching_signals = []
    required_filters = []
    for name, specification in active.items():
        role = config.get(f'{name}_role', 'signal') if version == 3 else 'filter'
        if role not in ('signal', 'filter'):
            return False, None
        if name in EMA_V2_VALUE_CONDITIONS:
            limit = _ema_v2_number(specification.get('value') if isinstance(specification, dict)
                                   else config.get(f'{name}_value'))
            if limit is None or (name.startswith('spread_absolute') and limit < 0):
                return False, None
            observed = spread(name.startswith('spread_absolute'))
            passed = observed is not None and (observed >= limit if name.endswith('min') else observed <= limit)
        else:
            passed = bool(conditions[name]())
        if version == 3:
            if role == 'signal' and passed:
                matching_signals.append(name)
            elif role == 'filter':
                required_filters.append((name, passed))
        else:
            if not passed:
                return False, None
            reasons.append(name)
    if version == 3:
        # Solo filtros o un bloque vacío nunca constituyen una señal EMA.
        # Cualquier señal cierta (OR), confirmada por todos los filtros (AND).
        if not matching_signals or not all(passed for _, passed in required_filters):
            return False, None
        return True, ('EMA v3 ' + side.upper() + ' OR: ' + ', '.join(matching_signals)
                      + (' | AND filtros: ' + ', '.join(n for n, _ in required_filters)
                         if required_filters else ''))
    return True, 'EMA v2 ' + side.upper() + ' AND: ' + ', '.join(reasons)

# ----------------------------------------------------------------------
# --- Actualización de Estado ---
# ----------------------------------------------------------------------
def update_ema_state(strategy_self: 'StrategySelf', verificar_estado_indicador_func: 'CheckStateFunc') -> None:
    """
    Actualiza el estado dinámico (STATE) de la EMA Lenta (ma_slow) basado en sus últimos valores.

    Este estado se almacena como variables booleanas de instancia (ej. `ema_slow_minimo_STATE`) 
    para ser utilizado posteriormente por las funciones de señal y filtrado.

    Parameters
    ----------
    strategy_self : StrategySelf
        Instancia de la clase System (Strategy), que accede a `self.ema_slow_series`.
    verificar_estado_indicador_func : CheckStateFunc
        Función auxiliar que calcula el estado dinámico (minimo, maximo, ascendente, descendente) 
        de una serie de pandas.

    Returns
    -------
    None
        Actualiza los atributos de estado de la instancia `strategy_self` directamente.
    """
    if strategy_self.ema_slow_series is not None:
        estado_ema = verificar_estado_indicador_func(strategy_self.ema_slow_series)
        strategy_self.ema_slow_minimo_STATE = estado_ema['minimo']
        strategy_self.ema_slow_maximo_STATE = estado_ema['maximo']
        strategy_self.ema_slow_ascendente_STATE = estado_ema['ascendente']
        strategy_self.ema_slow_descendente_STATE = estado_ema['descendente']

# ----------------------------------------------------------------------
# --- Lógica de Compra (Señales OR) ---
# ----------------------------------------------------------------------
def check_ema_buy_signal(strategy_self: 'StrategySelf', condicion_base_tecnica: bool) -> Tuple[bool, Optional[str]]:
    """
    Revisa las señales de compra (lógica OR) generadas por la EMA (Cruce, Mínimo o Ascendente).

    Cualquiera de estas señales puede establecer la `condicion_base_tecnica` como True.
    
    IMPORTANTE: Las señales de EMA SOLO se activan si están EXPLÍCITAMENTE habilitadas en la configuración.
    No se activan automáticamente incluso si los estados técnicos son favorables.

    Parameters
    ----------
    strategy_self : StrategySelf
        Instancia de la estrategia, que contiene las series EMA y las configuraciones del usuario.
    condicion_base_tecnica : bool
        Condición técnica global actual (el resultado de las señales OR anteriores).

    Returns
    -------
    tuple
        - bool: Nueva `condicion_base_tecnica` (True si se activó una señal OR).
        - Optional[str]: Razón del log de la señal activada, o None si no hay señal de EMA.
    """
    if _ema_v2(strategy_self):
        triggered, reason = _ema_v2_evaluate(strategy_self, 'buy')
        return bool(condicion_base_tecnica or triggered), reason

    log_reason = None
    
    # (A) Lógica de Cruce (EMA Rápida cruza encima de la EMA Lenta)
    # SOLO se activa si ema_cruce_signal está explícitamente habilitado
    if strategy_self.ema_cruce_signal and strategy_self.ema_fast_series is not None and strategy_self.ema_slow_series is not None:
        # La función 'crossover' verifica si la primera serie cruza sobre la segunda en el tick actual.
        cond_tendencia_cruce = crossover(strategy_self.ema_fast_series, strategy_self.ema_slow_series)
        if cond_tendencia_cruce:
            log_reason = "EMA Cruce Rápida/Lenta"
            # Usa el operador |= (OR a nivel de bit) para mantener el estado True si ya lo estaba.
            condicion_base_tecnica |= cond_tendencia_cruce

    # (B) Lógica de Estado (Señal OR basada en el estado dinámico de la EMA Lenta)
    # SOLO se activan si están explícitamente habilitadas en la configuración
    
    # 1. Señal OR por MÍNIMO: SOLO si el usuario explícitamente activó ema_slow_minimo=True
    if getattr(strategy_self, 'ema_slow_minimo', False) and strategy_self.ema_slow_minimo_STATE:
        log_reason = "EMA Lenta Minimo"
        condicion_base_tecnica = True

    # 2. Señal OR por ASCENDENTE: SOLO si el usuario explícitamente activó ema_slow_ascendente=True
    if getattr(strategy_self, 'ema_slow_ascendente', False) and strategy_self.ema_slow_ascendente_STATE:    
        log_reason = "EMA Lenta Ascendente"
        condicion_base_tecnica = True     
        
    return condicion_base_tecnica, log_reason

# ----------------------------------------------------------------------
# --- Filtro Global de Compra (Condición AND) ---
# ----------------------------------------------------------------------
def apply_ema_global_filter(strategy_self: 'StrategySelf', condicion_base_tecnica: bool) -> bool:
    """
    Aplica el filtro global excluyente (Condición AND) de la EMA Lenta.

    Aplica las restricciones configuradas para la EMA Lenta.

    Si `ema_slow_descendente` está habilitado y la EMA lenta está descendiendo,
    bloquea la compra. El resto de estados configurados se evalúan igualmente
    como condiciones globales de entrada.

    Parameters
    ----------
    strategy_self : StrategySelf
        Instancia de la estrategia con los parámetros de filtrado activados.
    condicion_base_tecnica : bool
        Condición técnica global actual.

    Returns
    -------
    bool
        La `condicion_base_tecnica` modificada (False si falla el filtro, True en caso contrario).
    """

    if _ema_v2(strategy_self):
        # Las condiciones v2 son señales, nunca vetos globales implícitos.
        # Conservar los tres límites de precio heredados si se configuraron.
        return _ema_v2_global_price_filters(strategy_self, condicion_base_tecnica)

    # ======================================================================
    # --- FILTRO CONFIGURABLE: EMA LENTA DESCENDENTE ---
    # ======================================================================
    # Si el switch `ema_slow_descendente` está activo, bloquea la compra
    # mientras la EMA lenta esté descendiendo.
    if getattr(strategy_self, 'ema_slow_descendente', False) and hasattr(strategy_self, 'ema_slow_descendente_STATE') and strategy_self.ema_slow_descendente_STATE:
        return False  # VETO por EMA descendente habilitado por configuración
    
    # ======================================================================
    # --- FILTROS CONFIGURABLES (si estan habilitados) ---
    # ======================================================================
    
    # Determinar si el filtro EMA Lenta está habilitado según los flags disponibles
    ema_filter_enabled = any([
        getattr(strategy_self, 'ema_slow_minimo', False),
        getattr(strategy_self, 'ema_slow_maximo', False),
        getattr(strategy_self, 'ema_slow_ascendente', False),
        getattr(strategy_self, 'ema_cruce_signal', False),
    ])

    # Si ningún otro flag relacionado con EMA Lenta está activado,
    # devolvemos la condición original.
    if not ema_filter_enabled:
        return condicion_base_tecnica

    # ⚠️ Lógica de DENIEGO (Si se intenta comprar en tendencia MAXIMO)
    if getattr(strategy_self, 'ema_slow_maximo', False) and strategy_self.ema_slow_maximo_STATE:
        return False # DENIEGO: Máximo local detectado

    # ✅ Lógica de REQUERIMIENTO (Asegura que se cumpla el estado deseado)
    # Si el usuario REQUIERE MÍNIMO pero el estado NO es MÍNIMO, se deniega.
    if getattr(strategy_self, 'ema_slow_minimo', False) and not strategy_self.ema_slow_minimo_STATE:
        return False # DENIEGO: Requerimiento de mínimo no cumplido
    
    # Si el usuario REQUIERE ASCENDENTE pero el estado NO es ASCENDENTE, se deniega.
    if getattr(strategy_self, 'ema_slow_ascendente', False) and not strategy_self.ema_slow_ascendente_STATE:
        return False # DENIEGO: Requerimiento de ascendente no cumplido

    # ======================================================================
    # --- FILTROS DE PRECIO ADICIONALES (Porcentajes) ---
    # ======================================================================
    
    # Obtener el precio actual (último close)
    if hasattr(strategy_self, 'data') and len(strategy_self.data) > 0:
        current_price = strategy_self.data.Close[-1]
        
        # 1. FILTRO: Precio por encima de EMA Lenta (en porcentaje)
        ema_price_above_slow_pct = getattr(strategy_self, 'ema_price_above_slow_pct', 0)
        if ema_price_above_slow_pct > 0 and strategy_self.ema_slow_series is not None and len(strategy_self.ema_slow_series) > 0:
            ema_slow_value = strategy_self.ema_slow_series[-1]
            threshold_slow = ema_slow_value * (1 + ema_price_above_slow_pct / 100)
            if current_price > threshold_slow:
                return False  # DENIEGO: Precio demasiado por encima de EMA Lenta
        
        # 2. FILTRO: Precio por encima de EMA Rápida (en porcentaje)
        ema_price_above_fast_pct = getattr(strategy_self, 'ema_price_above_fast_pct', 0)
        if ema_price_above_fast_pct > 0 and strategy_self.ema_fast_series is not None and len(strategy_self.ema_fast_series) > 0:
            ema_fast_value = strategy_self.ema_fast_series[-1]
            threshold_fast = ema_fast_value * (1 + ema_price_above_fast_pct / 100)
            if current_price > threshold_fast:
                return False  # DENIEGO: Precio demasiado por encima de EMA Rápida
        
        # 3. FILTRO: EMA Rápida por encima de EMA Lenta (en porcentaje)
        ema_fast_above_slow_pct = getattr(strategy_self, 'ema_fast_above_slow_pct', 0)
        if ema_fast_above_slow_pct > 0 and strategy_self.ema_fast_series is not None and strategy_self.ema_slow_series is not None:
            if len(strategy_self.ema_fast_series) > 0 and len(strategy_self.ema_slow_series) > 0:
                ema_fast_value = strategy_self.ema_fast_series[-1]
                ema_slow_value = strategy_self.ema_slow_series[-1]
                threshold_spread = ema_slow_value * (1 + ema_fast_above_slow_pct / 100)
                if ema_fast_value > threshold_spread:
                    return False  # DENIEGO: EMA Rápida demasiado por encima de EMA Lenta

    return condicion_base_tecnica

# ----------------------------------------------------------------------
# --- Lógica de Venta (Cierre Técnico) ---
# ----------------------------------------------------------------------
def check_ema_sell_signal(strategy_self: 'StrategySelf') -> Tuple[bool, Optional[str]]:
    """
    Revisa la señal de venta de cierre técnico basada en el estado de la EMA Lenta.

    La señal de venta se activa si:
    1. El usuario activó la opción "Descendente" (ema_slow_descendente=True) Y la EMA está descendiendo
    2. El usuario activó la opción "Máximo" (ema_slow_maximo=True) Y la EMA detecta un máximo local

    ** IMPORTANTE: Esta lógica AHORA lee directamente los flags de configuración (ema_slow_descendente y 
    ema_slow_maximo), no depende de un parámetro externo ema_sell_logic que no pasa desde el formulario.

    Parameters
    ----------
    strategy_self : StrategySelf
        Instancia de la estrategia.

    Returns
    -------
    tuple
        - bool: True si la señal de venta está activa.
        - Optional[str]: Descripción del cierre para el log, o None.
    """
    
    if _ema_v2(strategy_self):
        return _ema_v2_evaluate(strategy_self, 'sell')

    # ======================================================================
    # OPCIÓN 1: Usuario seleccionó "Decreciente" → Cierra si EMA desciende
    # ======================================================================
    # Si el usuario tiene el switch 'Descendente' activado en la UI para VENTA
    if getattr(strategy_self, 'ema_slow_descendente', False) and strategy_self.ema_slow_descendente_STATE:
        return True, "EMA Lenta Descendente"
    
    # ======================================================================
    # OPCIÓN 2: Usuario seleccionó "Máximo" → Cierra si EMA toca máximo local
    # ======================================================================
    # Si el usuario tiene el switch 'Máximo' activado en la UI para VENTA
    if getattr(strategy_self, 'ema_slow_maximo', False) and strategy_self.ema_slow_maximo_STATE:
        return True, "Máximo en EMA Lenta"

    # ======================================================================
    # OPCIÓN 3: Cruce descendente (EMA Rápida cruza por debajo de EMA Lenta)
    # ======================================================================
    # Si el usuario tiene habilitado el cruce de EMA para señales (mismo flag usado en compra),
    # interpretamos que un cruce descendente debe producir una venta técnica.
    if getattr(strategy_self, 'ema_cruce_signal', False) and strategy_self.ema_fast_series is not None and strategy_self.ema_slow_series is not None:
        # Usamos 'crossover' invirtiendo el orden para detectar cruce hacia abajo
        cond_tendencia_crossdown = crossover(strategy_self.ema_slow_series, strategy_self.ema_fast_series)
        if cond_tendencia_crossdown:
            return True, "EMA Cruce Rápida/Lenta (CrossDown)"

    return False, None

def _ema_v2_global_price_filters(strategy_self, allowed):
    """Filtros porcentuales globales explícitos, sin depender de flags OR."""
    if not allowed:
        return False
    data = getattr(strategy_self, 'data', None)
    try:
        price = _ema_v2_number(data.Close[-1]) if data is not None and len(data) else None
    except (AttributeError, IndexError, TypeError):
        price = None
    for attr, series in (
        ('ema_price_above_slow_pct', getattr(strategy_self, 'ema_slow_series', None)),
        ('ema_price_above_fast_pct', getattr(strategy_self, 'ema_fast_series', None)),
    ):
        limit = _ema_v2_number(getattr(strategy_self, attr, 0))
        if limit is None or limit <= 0:
            continue
        values = _ema_v2_series(series)
        if price is None or not values or values[-1] is None:
            return False
        if price > values[-1]*(1+limit/100):
            return False
    limit = _ema_v2_number(getattr(strategy_self, 'ema_fast_above_slow_pct', 0))
    if limit is not None and limit > 0:
        fast = _ema_v2_series(getattr(strategy_self, 'ema_fast_series', None))
        slow = _ema_v2_series(getattr(strategy_self, 'ema_slow_series', None))
        if not fast or not slow or fast[-1] is None or slow[-1] is None:
            return False
        if fast[-1] > slow[-1]*(1+limit/100):
            return False
    return True
