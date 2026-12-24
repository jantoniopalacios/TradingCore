"""Preferencias operativas del Scheduler: no son parámetros de estrategia."""
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


DAILY_SCHEDULER_HOUR = 23


def ultimo_cierre_diario(now=None):
    """Corte conservador para mercados del piloto: 23:00 Madrid, L-V.

    No es un calendario bursátil universal. Si falta la vela de la fecha
    objetivo, la descarga programada debe omitir el activo, no asumir cierre.
    """
    madrid = ZoneInfo('Europe/Madrid')
    if now is None:
        now = datetime.now(madrid)
    elif now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('La hora de referencia debe incluir zona horaria')
    else:
        now = now.astimezone(madrid)
    cutoff = now.replace(hour=DAILY_SCHEDULER_HOUR, minute=0, second=0, microsecond=0)
    if now < cutoff:
        cutoff -= timedelta(days=1)
    while cutoff.weekday() >= 5:
        cutoff -= timedelta(days=1)
    return cutoff


def config_usuario(value):
    """Recupera un objeto JSON; una configuración inválida no habilita jobs."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            return {}
    return value if isinstance(value, dict) else {}


def scheduler_activo(config):
    """Activación explícita: True booleano o texto true; cualquier otro valor, no."""
    value = config_usuario(config).get('scheduler_activo')
    return value is True or (isinstance(value, str) and value.strip().lower() == 'true')


def scheduler_activo_texto(config):
    return 'True' if scheduler_activo(config) else 'False'
