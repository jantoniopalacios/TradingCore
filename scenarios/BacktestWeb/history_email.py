"""Informe automatico: misma proyeccion y catalogo que Seguimiento de activos."""
from html import escape

from .execution_metadata import stored_params, stored_execution_state
from .history_summary import asset_summary
from .history_columns import HISTORY_COLUMN_BY_KEY, HISTORY_VIEWS, project_history_row


def load_tracking_rows(user_id, result_ids):
    """Leer exclusivamente los resultados confirmados de esta ejecucion."""
    from sqlalchemy.orm import defer
    from .database import ResultadoBacktest
    from .history_queries import latest_position_events

    ids = set(result_ids)
    if not ids or len(ids) != len(result_ids):
        raise ValueError("Identificadores de resultado incompletos")
    results = ResultadoBacktest.query.options(defer(ResultadoBacktest.grafico_html)).filter(
        ResultadoBacktest.usuario_id == user_id,
        ResultadoBacktest.id.in_(ids),
    ).all()
    if {r.id for r in results} != ids or len({r.id_estrategia for r in results}) != 1:
        raise ValueError("No se pudo recuperar la tanda completa del usuario")
    events = latest_position_events(list(ids))
    rows = []
    for result in results:
        params = stored_params(result.params_tecnicos)
        state = stored_execution_state(params)
        event = events.get(result.id)
        legacy = None
        if event:
            legacy = "Dentro" if event.tipo.upper() in ("COMPRA", "BUY") else "Fuera"
        row = project_history_row(
            asset_summary(result, params, state), state, symbol=result.symbol,
            last_change=event.fecha if event else None, legacy_position=legacy,
        )
        rows.append((result.intervalo, row))
    return sorted(rows, key=lambda item: item[1]["values"]["symbol"].lower())


# Colores Bootstrap equivalentes, en linea para clientes de correo.
_MUTED, _GREEN, _RED, _WARNING = "#6c757d", "#198754", "#dc3545", "#664d03"


def _color(value):
    return _MUTED if value is None or value == 0 else (_GREEN if value > 0 else _RED)


def _number(value, unit="", decimals=2, signed=False):
    if value is None:
        return "N/D"
    sign = "+" if signed and value > 0 else ""
    return sign + f"{value:.{decimals}f}".replace("-0.00", "0.00") + unit


def _date(value, interval):
    if not value:
        return "—"
    if interval in ("1d", "1wk", "1mo", "3mo") and value.endswith((" 00:00:00", "T00:00:00")):
        return value[:10]
    return value


def _lines(column, interval, row, all_accredited):
    """Cada linea lleva texto plano y estilos seguros; nunca HTML procedente de SQL."""
    key = column["key"]
    value = row["values"][key]

    def line(text, color=None, extra=""):
        return (text, (f"color:{color};" if color else "") + extra)

    if key == "symbol":
        return [line(value + ("" if row["metrics_accredited"] else "*"),
                     extra="font-weight:bold;")]
    if key == "last_change":
        return [line(_date(value, interval), _MUTED)]
    if key == "position":
        lines = [line("N/D", _MUTED) if value is None else line(
            value, "#ffffff", f"background-color:{_GREEN if value == 'Dentro' else _MUTED};"
            "font-weight:bold;padding:2px 6px;border-radius:4px;")]
        if row["position_accredited"]:
            for position in row["positions"]:
                size = position["size"]
                size = int(size) if size is not None and size == int(size) else size
                lines.append(line(f"{size if size is not None else 'N/D'} uds."))
            lines.extend(line(f"{signal} pendiente", _WARNING) for signal in row["pending_signals"])
            if not all_accredited:
                lines.append(line("Simulado", _MUTED))
        else:
            lines.append(line("Sin estado final acreditado", _MUTED))
        return lines
    if key in ("stop_loss", "stop_distance"):
        lines = []
        for position in row["positions"]:
            if key == "stop_loss":
                stop = position["stop"]
                lines.append(line(f"SL {stop:.2f}" if stop is not None else "sin stop"))
            else:
                distance = position["stop_distance"]
                lines.append(line(_number(distance, "%"), _MUTED if distance is None else None))
        return lines or [line("N/D", _MUTED)]

    color = _MUTED if value is None else None
    if column["color"] == "value":
        color = _color(value)
    elif column["color"] == "direction":
        color = _color(row["changes"].get(key))
    text = _number(value, column["unit"], column["decimals"], column["signed"])
    if column["color"] == "direction" and value is not None:
        text += " " + {"up": "↑", "down": "↓", "flat": "→"}.get(row["directions"].get(key), "N/D")
    return [line(text, color)]


def render_tracking_report(rows, header, notices=""):
    """Devolver (texto, HTML) con las mismas diez columnas, sin acciones web."""
    columns = [HISTORY_COLUMN_BY_KEY[key] for key in HISTORY_VIEWS["tracking"]["columns"]
               if HISTORY_COLUMN_BY_KEY[key]["kind"] != "action"]
    all_accredited = all(row["position_accredited"] for _, row in rows)
    labels = [column["label"] for column in columns]
    plain = [header.rstrip(), "", " | ".join(labels)]
    table_style = "border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums;"
    cell_style = "padding:6px;border-bottom:1px solid #dee2e6;vertical-align:middle;white-space:nowrap;"
    html = ['<!doctype html><html lang="es"><body style="font-family:Arial,sans-serif;color:#212529;">',
            '<div style="font-size:14px;line-height:1.5;">' + escape(header.strip()).replace("\n", "<br>") + '</div>',
            f'<table style="{table_style}" cellpadding="0" cellspacing="0"><thead><tr>']
    for column in columns:
        align = "right" if column["kind"] in ("date", "number") else "left"
        html.append(f'<th scope="col" style="{cell_style}background-color:#e9ecef;text-align:{align};">'
                    f'{escape(column["label"])}</th>')
    html.append("</tr></thead><tbody>")
    for interval, row in rows:
        html.append("<tr>")
        texts = []
        for column in columns:
            align = "right" if column["kind"] in ("date", "number") else "left"
            lines = _lines(column, interval, row, all_accredited)
            texts.append("; ".join(text for text, _ in lines))
            content = "<br>".join(f'<span style="{style}">{escape(text)}</span>' if style else escape(text)
                                  for text, style in lines)
            html.append(f'<td style="{cell_style}text-align:{align};">{content}</td>')
        html.append("</tr>")
        plain.append(" | ".join(texts))
    html.append("</tbody></table>")
    if notices:
        plain.extend(("", notices.strip()))
        html.append('<p style="font-size:13px;">' + escape(notices.strip()).replace("\n", "<br>") + '</p>')
    html.append("</body></html>")
    return "\n".join(plain), "".join(html)
