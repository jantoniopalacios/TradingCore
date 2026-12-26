"""Proyeccion de solo lectura para el detalle de HIST-01."""
import json
from collections import defaultdict
from datetime import datetime
from .history_summary import asset_summary, number
from trading_engine.core.history_metrics import HISTORY_METRICS_KEY, stored_history_metrics
from trading_engine.core.history_indicators import HISTORY_INDICATORS_KEY
from .execution_metadata import EXECUTION_STATE_KEY


def mapping(value):
    return value if isinstance(value, dict) else {}


def event_detail(trade):
    try:
        context = mapping(json.loads(trade.signal_context or '{}'))
    except (TypeError, ValueError):
        context = {}
    execution = mapping(context.get('execution'))
    tag = context.get('trade_tag')
    indicators = mapping(context.get('indicadores'))
    trigger = context.get('trigger')
    trigger_values = mapping(indicators.get(trigger)) if isinstance(trigger, str) else {}
    economic = trade.tipo != 'ACT_SL'
    return dict(id=trade.id, kind=trade.tipo, date=trade.fecha,
                description=trade.descripcion, tag=tag if isinstance(tag, str) and tag else None,
                signal_date=context.get('fecha_senal'), trigger=trigger,
                trigger_values={key: val for key, val in trigger_values.items()
                                if isinstance(val, (str, bool, int, float))},
                indicator_values={name: {key: val for key, val in fields.items()
                                          if isinstance(val, (str, bool, int, float))}
                                  for name, fields in indicators.items() if isinstance(fields, dict)},
                close=number(context.get('precio_close')),
                entry=number(trade.precio_entrada) if economic else None,
                exit=number(trade.precio_salida) if economic else None,
                pnl=number(trade.pnl_absoluto) if economic else None,
                return_pct=number(trade.retorno_pct) if economic else None,
                size=number(execution.get('size')), commission=number(execution.get('commission_total')),
                status=execution.get('status'), model=execution.get('model'),
                model_version=execution.get('model_version'),
                stop=number(context.get('stop_loss')), previous_stop=number(context.get('stop_anterior')),
                stop_source=context.get('stop_source'), context=context)


def _confirmed(event, params):
    expected = 'stop_update' if event['kind'] == 'ACT_SL' else 'executed'
    return (event['tag'] and event['kind'] in ('COMPRA', 'VENTA', 'ACT_SL')
            and event['status'] == expected
            and bool(params.get('execution_model')) and bool(params.get('execution_model_version'))
            and event['model'] == params['execution_model']
            and event['model_version'] == params['execution_model_version'])


def _complete_sum(values):
    return number(sum(values)) if all(value is not None for value in values) else None


def _duration(start, end):
    try:
        seconds = (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()
    except (ValueError, TypeError, OverflowError):
        return None
    return seconds if seconds >= 0 else None


def operation_groups(events, params, state):
    """Una operacion por tag local al resultado. No emparejar por fechas ni FIFO."""
    by_tag = defaultdict(list)
    unmatched = 0
    for event in events:
        if event['tag']:
            by_tag[event['tag']].append(event)
        else:
            unmatched += 1
    opened = defaultdict(list)
    if state is not None:
        for pos in state['open_positions']:
            tag = pos.get('tag')
            if isinstance(tag, str) and tag:
                opened[tag].append(pos)
    groups = []
    for tag, rows in by_tag.items():
        buys = [row for row in rows if row['kind'] == 'COMPRA']
        sells = [row for row in rows if row['kind'] == 'VENTA']
        updates = [row for row in rows if row['kind'] == 'ACT_SL']
        if (len(buys) != 1 or len(sells) > 1 or
                not all(_confirmed(row, params) for row in rows)):
            unmatched += len(rows)
            continue
        buy = buys[0]
        sell = sells[0] if sells else None
        size = buy['size']
        positions = opened[tag]
        duration = _duration(buy['date'], sell['date']) if sell else None
        valid = size is not None and size > 0 and buy['entry'] is not None and buy['entry'] > 0
        if sell:
            valid = (valid and not positions and sell['size'] == -size and
                     sell['entry'] == buy['entry'] and sell['exit'] is not None and
                     sell['exit'] > 0 and duration is not None)
        else:
            valid = (valid and len(positions) == 1 and
                     number(positions[0].get('size')) == size and
                     number(positions[0].get('entry_price')) == buy['entry'])
        if valid:
            for update in updates:
                if (_duration(buy['date'], update['date']) is None or
                        (sell and _duration(update['date'], sell['date']) is None)):
                    valid = False
                    break
        if not valid:
            unmatched += len(rows)
            continue
        if sell:
            # Ultimo nivel registrado: cierre, ultima actualizacion o entrada.
            # Las filas llegan en orden cronologico determinista desde SQL.
            last_stop = next((row['stop'] for row in [sell, *reversed(updates), buy]
                              if row['stop'] is not None and row['stop'] > 0), None)
        else:
            # El estado nativo final es la autoridad para una posicion abierta.
            last_stop = number(positions[0].get('stop'))
            if last_stop is not None and last_stop <= 0:
                last_stop = None
        groups.append(dict(tag=tag, buy=buy, sell=sell, updates=updates, duration=duration,
                           last_stop=last_stop, position=positions[0] if not sell else None))
    return groups, unmatched


def final_positions(state):
    if state is None:
        return []
    last = number(state.get('last_close'))
    positions = []
    for raw in state['open_positions']:
        size = number(raw.get('size'))
        entry = number(raw.get('entry_price'))
        stop = number(raw.get('stop'))
        pnl = number(raw.get('unrealized_pnl_gross'))
        cost = number(size * entry) if size is not None and size > 0 and entry is not None and entry > 0 else None
        positions.append(dict(tag=raw.get('tag'), date=raw.get('entry_time'), size=size,
                              entry=entry, stop=stop, last=last, market_value=number(raw.get('market_value')),
                              pnl=pnl, gross_return=number(100 * pnl / cost) if pnl is not None and cost else None,
                              stop_distance=number(100 * (last - stop) / last)
                              if size is not None and size > 0 and last is not None and last > 0 and stop is not None else None))
    return positions


def detail_summary(result, params, state, sales):
    summary = asset_summary(result, params, state)
    snapshot = stored_history_metrics(params)
    metrics = dict(snapshot['metrics']) if snapshot else {}
    metrics.update(summary)
    if not snapshot:
        metrics.update(sortino_ratio=number(result.sortino_ratio), expectancy_pct=number(result.expectancy))
    cash = number(state.get('cash_initial')) if state else None
    equity = number(state.get('equity_final')) if state else None
    realized = commissions = latent = None
    if state is not None:
        count = number(state.get('closed_trades'))
        tags = {row['tag'] for row in sales}
        if (count == summary['closed'] == len(sales) == len(tags)
                and all(row['kind'] == 'VENTA' and _confirmed(row, params) for row in sales)):
            realized = _complete_sum([row['pnl'] for row in sales])
            commissions = _complete_sum([row['commission'] for row in sales])
        latent = _complete_sum([pos['pnl'] for pos in final_positions(state)])
    return dict(metrics=metrics, cash=cash if state else number(result.cash_inicial),
                equity=equity, net=number(equity-cash) if equity is not None and cash is not None else None,
                realized=realized, commissions=commissions, latent=latent,
                last_close=number(state.get('last_close')) if state else None)


def configuration_values(result, params):
    """Excluir instantaneas internas; conservar configuracion escalar existente."""
    values = {key: value for key, value in params.items()
              if key not in (EXECUTION_STATE_KEY, HISTORY_METRICS_KEY, HISTORY_INDICATORS_KEY) and
              (value is None or isinstance(value, (str, bool, int, float)))}
    values.update(Cash_Inicial=result.cash_inicial, Comision=result.comision,
                  Fecha_Inicio=result.fecha_inicio_datos, Fecha_Fin=result.fecha_fin_datos,
                  Intervalo=result.intervalo)
    return {key: number(value) if isinstance(value, float) else value for key, value in values.items()}
