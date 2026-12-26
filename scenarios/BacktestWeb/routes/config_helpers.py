import json
from datetime import datetime

from trading_engine.core.execution_model import EXECUTION_MODEL_DEFAULT, validate_execution_model
from ..execution_metadata import EXECUTION_STATE_KEY
from ..scheduler_preferences import scheduler_activo_texto
from trading_engine.core.history_metrics import HISTORY_METRICS_KEY
from trading_engine.core.history_indicators import HISTORY_INDICATORS_KEY
from trading_engine.indicators.Filtro_Momentum import BUY_CONDITIONS, SELL_CONDITIONS, GLOBAL_CONDITIONS

MOMENTUM_BOOLEAN_FIELDS = ('momentum_active',) + tuple(
    f'momentum_global_{name}' for name in GLOBAL_CONDITIONS
)


def _normalize_momentum_config(config):
    """Normalize only Momentum fields; missing keys are inactive legacy defaults."""
    result = {}
    for key, default in [('momentum_period', 14), ('momentum_ema_period', 9)]:
        raw = config.get(key, default)
        if raw is None or raw == '':
            raw = default
        try:
            value = int(str(raw).strip())
            if value < 1:
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError(f'{key}: debe ser un entero positivo') from None
        result[key] = value
    for side, conditions in [('buy', BUY_CONDITIONS), ('sell', SELL_CONDITIONS)]:
        for name in conditions:
            key = f'momentum_{side}_{name}'
            role = config.get(key, 'off')
            if role not in ('off', 'signal', 'filter'):
                raise ValueError(f'{key}: rol no valido')
            result[key] = role
    for key in MOMENTUM_BOOLEAN_FIELDS:
        raw = str(config.get(key, False)).strip().lower()
        if raw not in ('true', 'on', '1', 'yes', 'false', 'off', '0', 'no', ''):
            raise ValueError(f'{key}: valor booleano no valido')
        result[key] = 'True' if raw in ('true', 'on', '1', 'yes') else 'False'
    return result

from .helpers import (
    _build_strategy_short_title_from_params,
    _normalize_symbol_token,
    _sanitize_filename_component,
)


def _extract_symbols_from_form_data(form_data):
    contenido = form_data.get('symbols_content', '') or ''
    raw_activos = contenido.replace(';', ',').replace('\n', ',').replace('\r', ',')
    normalized = [_normalize_symbol_token(s) for s in raw_activos.split(',')]
    return list(dict.fromkeys([s for s in normalized if s]))


def _build_config_params_from_form_data(form_data, boolean_fields, include_dates=False):
    excluded = {'symbols_content', 'action', 'config_file_name', 'ema_legacy_conversion_confirmed',
                EXECUTION_STATE_KEY, HISTORY_METRICS_KEY, HISTORY_INDICATORS_KEY, 'execution_model_version'}
    if not include_dates:
        excluded.update({'end_date', 'fecha_fin'})

    config_params = {k: v for k, v in form_data.items() if k not in excluded}
    config_params['execution_model'] = validate_execution_model(
        form_data.get('execution_model', EXECUTION_MODEL_DEFAULT)
    )

    # Preferencia operativa independiente del correo y de los parámetros del motor.
    config_params['scheduler_activo'] = scheduler_activo_texto(form_data)

    # Preferencia operativa por usuario; nunca se interpreta como parámetro de estrategia.
    raw_limit = form_data.get('tandas_historial_max', 10)
    if str(raw_limit).strip() not in {str(i) for i in range(1, 11)}:
        raise ValueError('Tandas a conservar debe ser un entero entre 1 y 10')
    config_params['tandas_historial_max'] = int(raw_limit)

    # El usuario debe confirmar expresamente el borrado de tandas sobrantes.
    # No se habilita por el mero hecho de tener configurado un limite.
    opt_in = form_data.get('historial_retencion_autorizada', '')
    if str(opt_in).strip().lower() not in {'', 'true', 'on', '1'}:
        raise ValueError('Autorizacion de conservacion invalida')
    config_params['historial_retencion_autorizada'] = (
        'True' if str(opt_in).strip().lower() in {'true', 'on', '1'} else 'False'
    )

    # Los formularios operativos nuevos solo admiten EMA actual (version interna 3).
    if str(form_data.get('ema_config_version', '3')).strip() != '3':
        raise ValueError('Solo se permite configurar EMA actual (version 3)')
    config_params['ema_config_version'] = '3'
    from trading_engine.indicators.Filtro_EMA import EMA_V2_BOOLEAN_CONDITIONS
    version = '3'
    for side in ('buy', 'sell'):
        prefix = f'ema_v{version}_{side}_'
        for suffix in ('lookback', 'confirmation_bars'):
            value = str(form_data.get(prefix + suffix, '1')).strip()
            if not value.isdecimal() or int(value) < 1:
                raise ValueError(f'{prefix}{suffix} debe ser un entero positivo')
        value = form_data.get(prefix + 'minimum_change_pp', '0')
        try:
            threshold = float(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f'{prefix}minimum_change_pp debe ser un número') from exc
        import math
        if not math.isfinite(threshold) or threshold < 0:
            raise ValueError(f'{prefix}minimum_change_pp debe ser positivo o cero')
        if form_data.get(prefix + 'change_mode', 'cumulative') not in ('per_bar', 'cumulative'):
            raise ValueError(f'{prefix}change_mode no válido')
        if version == '3':
            for name in EMA_V2_BOOLEAN_CONDITIONS:
                role = form_data.get(prefix + name + '_role', 'signal')
                if role not in ('signal', 'filter'):
                    raise ValueError(f'{prefix}{name}_role invalido')
        for name in ('spread_signed_min', 'spread_signed_max',
                     'spread_absolute_min', 'spread_absolute_max'):
            if prefix + name in form_data:
                try:
                    limit = float(form_data.get(prefix + name + '_value'))
                except (TypeError, ValueError) as exc:
                    raise ValueError(f'{prefix}{name}_value debe ser numérico') from exc
                if not math.isfinite(limit) or ('absolute' in name and limit < 0):
                    raise ValueError(f'{prefix}{name}_value fuera de rango')

    for field in boolean_fields:
        config_params[field] = 'True' if field in form_data else 'False'

    config_params.update(_normalize_momentum_config(config_params))

    if include_dates:
        end_date_value = form_data.get('end_date') or form_data.get('fecha_fin')
        if end_date_value:
            config_params['end_date'] = end_date_value

    return config_params


def _build_default_snapshot_filename(username, config_params):
    stamp = datetime.now().strftime('%Y%m%d')
    strategy_title = _sanitize_filename_component(
        _build_strategy_short_title_from_params(config_params)
    )
    username_part = _sanitize_filename_component(username)
    return f"{stamp}-{strategy_title}-{username_part}.json"


def _build_effective_graph_config(resultado):
    try:
        params = json.loads(resultado.params_tecnicos) if resultado.params_tecnicos else {}
        if not isinstance(params, dict):
            return None
    except (TypeError, ValueError):
        return None

    if not params:
        return None
    config_final = dict(params)
    # Los metadatos de un resultado nunca son parametros ejecutables.
    config_final.pop(EXECUTION_STATE_KEY, None)
    config_final.pop(HISTORY_METRICS_KEY, None)
    config_final.pop(HISTORY_INDICATORS_KEY, None)

    start_date = resultado.fecha_inicio_datos or config_final.get('start_date') or config_final.get('START_DATE')
    end_date = resultado.fecha_fin_datos or config_final.get('end_date') or config_final.get('END_DATE')
    intervalo = resultado.intervalo or config_final.get('intervalo') or config_final.get('INTERVAL')

    if not start_date or not end_date or not intervalo:
        return None

    config_final['start_date'] = start_date
    config_final['START_DATE'] = start_date
    config_final['end_date'] = end_date
    config_final['END_DATE'] = end_date
    config_final['intervalo'] = intervalo
    config_final['INTERVAL'] = intervalo

    return config_final, start_date, end_date, intervalo
