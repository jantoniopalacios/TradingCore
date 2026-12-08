"""Contexto de decisiones y proyeccion del historial desde ejecuciones nativas.

El diario no almacena una segunda contabilidad. Cada solicitud de entrada
recibe un tag local al backtest; los precios, cantidades y resultados de las
operaciones se leen del motor cuando se construye el historial.
"""

import json
import math


_NA = "N/A"


def _date(value):
    return value.strftime('%Y-%m-%d %H:%M:%S')


def _row(event, tag, kind):
    row = {
        "Tipo": kind,
        "Precio_Entrada": _NA,
        "Precio_Salida": _NA,
        "PnL_Absoluto": _NA,
        "Retorno_Pct": _NA,
        "Comision_Total": _NA,
        "Stop_Loss_Inicial": _NA,
    }
    row.update(event)
    row["Trade_Tag"] = tag
    row["Fecha_Senal"] = event.get("Fecha")
    raw = event.get("Signal_Context") or "{}"
    context = json.loads(raw) if isinstance(raw, str) else dict(raw)
    context.update(trade_tag=tag, fecha_senal=row["Fecha_Senal"])
    row["Signal_Context"] = json.dumps(context, ensure_ascii=False)
    return row


class ExecutionJournal:
    """Vincula decisiones con operaciones mediante el tag nativo de entrada.

    Contrato actual de System: entradas largas, sin piramidar ni cerrar
    parcialmente. Los tags son locales a una ejecucion por simbolo.
    """

    def __init__(self):
        self.entry_signals = {}
        self.exit_signals = {}
        self.stop_updates = []
        self.protection_history = {}  # Exact native levels, including initial protection.
        self.protection = {}  # Nivel exacto y contexto vigente por tag; no es contabilidad.
        self._counter = 0
        self._seen_entries = set()
        self._seen_exits = set()
        self._closed_count = 0
        self._last_bar_count = 0
        self._pending_tags = ()

    def request_entry(self, strategy, event):
        self._counter += 1
        tag = f"TC-{self._counter}"
        if getattr(strategy, "native_stop_enabled", False):
            stop = float(strategy.my_stop_loss)
            if not math.isfinite(stop) or not 0 < stop < float(strategy.data.Close[-1]):
                raise ValueError("El stop inicial nativo debe ser positivo e inferior al cierre de la senal")
            strategy.buy(tag=tag, sl=stop)
            self._remember_protection(strategy, tag, event, stop, "TrailingBase")
        else:
            strategy.buy(tag=tag)
        self.entry_signals[tag] = dict(event)
        return tag

    def _remember_protection(self, strategy, tag, event, stop, source):
        self.protection[tag] = {
            "level": float(stop),
            "source": source,
            "event": dict(event),
            # next() se ejecuta despues del broker. El nivel no es retroactivo.
            "active_from_bar": len(strategy.data),
        }
        self.protection_history.setdefault(tag, []).append(dict(self.protection[tag]))

    def request_exit(self, strategy, event):
        tags = [trade.tag for trade in strategy.trades]
        if not tags or any(tag not in self.entry_signals for tag in tags):
            raise RuntimeError("Cierre solicitado sin entrada identificada")
        strategy.position.close()
        for tag in tags:
            self.exit_signals[tag] = dict(event)

    def record_stop_update(self, strategy, event, *, native_stop=None, source=None):
        for trade in strategy.trades:
            if trade.tag not in self.entry_signals:
                raise RuntimeError("Actualizacion de stop sin entrada identificada")
            if native_stop is not None:
                stop = float(native_stop)
                if not math.isfinite(stop) or not 0 < stop < float(strategy.data.Close[-1]):
                    raise ValueError("El nuevo stop nativo debe ser positivo e inferior al cierre")
                trade.sl = stop
                self._remember_protection(strategy, trade.tag, event, stop, source)
            self.stop_updates.append((trade.tag, dict(event)))

    def _native_stop_event(self, strategy, tag, record):
        """Atribuye una salida confirmada a su proteccion anterior, incluso en gaps.

        backtesting.py 0.6.5 puede vaciar SL al ejecutarlo en un gap. El
        registro de ejecucion, la vela de salida y el nivel vigente permiten
        identificar esa salida sin usar SL como identificador de causa. Solo
        se consulta una vela ya ejecutada; esta funcion no genera ordenes.
        Las salidas a mercado solicitadas se resuelven antes de esta funcion.
        """
        protection = self.protection.get(tag)
        if protection is None or "ExitBar" not in record:
            return None
        exit_bar = int(record["ExitBar"])
        if exit_bar < protection["active_from_bar"]:
            return None
        stop = protection["level"]
        opening = float(strategy.data.Open[exit_bar])
        low = float(strategy.data.Low[exit_bar])
        if low > stop or not math.isclose(float(record["ExitPrice"]), min(opening, stop),
                                         rel_tol=1e-12, abs_tol=1e-10):
            return None
        source = protection["source"]
        previous = protection["event"]
        raw = previous.get("Signal_Context") or "{}"
        context = json.loads(raw) if isinstance(raw, str) else dict(raw)
        context.update(
            trigger="stop_loss", stop_loss=stop, stop_source=source,
            fecha_stop_vigente=previous.get("Fecha"),
            fecha_activacion=_date(record["ExitTime"]),
            execution_cause="native_stop", execution_open=opening, execution_low=low,
        )
        return {
            "Symbol": self.entry_signals[tag]["Symbol"],
            "Fecha": previous.get("Fecha"),
            "Descripcion": f"StopLoss ({source})",
            "Stop_Loss_Inicial": round(stop, 2),
            "Signal_Context": json.dumps(context, ensure_ascii=False),
        }

    def observe(self, strategy):
        """Se llama al comienzo de next(), despues del procesamiento del broker."""
        self._last_bar_count = len(strategy.data)
        self._seen_entries.update(trade.tag for trade in strategy.trades)
        closed = strategy.closed_trades
        for trade in closed[self._closed_count:]:
            self._seen_entries.add(trade.tag)
            self._seen_exits.add(trade.tag)
        self._closed_count = len(closed)

    def capture_pending(self, strategy):
        """Conserva las solicitudes pendientes al cierre, antes de finalizar."""
        self._pending_tags = tuple(dict.fromkeys(
            order.tag for order in strategy.orders if not order.is_contingent
        ))

    def pending_signals(self):
        result = []
        for tag in self._pending_tags:
            if tag in self.exit_signals:
                result.append(dict(_row(self.exit_signals[tag], tag, "VENTA"), Estado="PENDIENTE"))
            elif tag in self.entry_signals:
                result.append(dict(_row(self.entry_signals[tag], tag, "COMPRA"), Estado="PENDIENTE"))
        return result

    def build_history(self, strategy, native_closed, *, exclude_finalization=True):
        """Construye eventos economicos solo desde operaciones ejecutadas.

        En el modo historico finalize_trades=True, el broker puede volver a
        procesar la ultima vela despues de next(). Esa repeticion no confirma
        una operacion operativa. Se conserva la entrada que ya existia, pero
        no se convierte una liquidacion artificial en una senal de venta.
        Las estadisticas nativas no se modifican en esta fase.
        """
        completed = self._last_bar_count == len(strategy.data)
        filter_replay = exclude_finalization and completed
        if not completed:
            # Una salida anticipada del broker no ejecuta la finalizacion normal.
            self.capture_pending(strategy)

        closed = {}
        opened = {}
        for record in native_closed.to_dict("records"):
            tag = record["Tag"]
            if tag not in self.entry_signals or tag in closed:
                raise RuntimeError(f"Operacion cerrada sin tag unico: {tag!r}")
            closed[tag] = record
        for trade in strategy.trades:
            tag = trade.tag
            if tag not in self.entry_signals or tag in opened or tag in closed:
                raise RuntimeError(f"Operacion abierta sin tag unico: {tag!r}")
            opened[tag] = trade

        history = []
        confirmed = set()
        for tag, entry in self.entry_signals.items():
            record = closed.get(tag)
            trade = opened.get(tag)
            if record is None and trade is None:
                continue  # Orden rechazada, cancelada o todavia pendiente.
            if filter_replay and tag not in self._seen_entries:
                continue  # Entrada procesada unicamente por la finalizacion.

            confirmed.add(tag)
            buy = _row(entry, tag, "COMPRA")
            buy.update(
                Fecha=_date(record["EntryTime"] if record is not None else trade.entry_time),
                Precio_Entrada=float(record["EntryPrice"] if record is not None else trade.entry_price),
                Size=int(record["Size"] if record is not None else trade.size),
            )
            history.append(buy)

            if record is None or (filter_replay and tag not in self._seen_exits):
                continue
            event = self.exit_signals.get(tag)
            if event is None:
                event = self._native_stop_event(strategy, tag, record)
            if event is None:
                # No inventar una causa de salida que no ha registrado System.
                event = {
                    "Symbol": entry["Symbol"],
                    "Descripcion": "Cierre del motor (motivo no identificado)",
                    "Signal_Context": '{"trigger":"cierre_motor"}',
                }
            sell = _row(event, tag, "VENTA")
            sell.update(
                Fecha=_date(record["ExitTime"]),
                Precio_Entrada=float(record["EntryPrice"]),
                Precio_Salida=float(record["ExitPrice"]),
                PnL_Absoluto=float(record["PnL"]),
                Retorno_Pct=float(record["ReturnPct"]) * 100,
                Comision_Total=float(record["Commission"]),
                Size=-int(record["Size"]),
            )
            history.append(sell)

        for tag, event in self.stop_updates:
            if tag in confirmed:
                history.append(_row(event, tag, "ACT_SL"))
        # En caso de misma vela: entrada, actualizacion, salida.
        priority = {"COMPRA": 0, "ACT_SL": 1, "VENTA": 2}
        sequence = {tag: index for index, tag in enumerate(self.entry_signals)}
        return sorted(history, key=lambda row: (row["Fecha"], sequence[row["Trade_Tag"]], priority[row["Tipo"]]))
