"""Consultas de solo lectura compartidas por el historial y el correo."""
from sqlalchemy import func

from .database import db, Trade


def latest_position_events(result_ids):
    """Ultima compra/venta por resultado, excluyendo cambios de SL."""
    if not result_ids:
        return {}
    last_ids = db.session.query(func.max(Trade.id)).filter(
        Trade.backtest_id.in_(result_ids),
        func.upper(Trade.tipo).in_(("COMPRA", "VENTA", "BUY", "SELL")),
    ).group_by(Trade.backtest_id)
    trades = db.session.query(Trade.backtest_id, Trade.fecha, Trade.tipo).filter(
        Trade.id.in_(last_ids)
    ).all()
    return {trade.backtest_id: trade for trade in trades}
