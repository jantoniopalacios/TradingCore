"""Preferencias operativas del Scheduler: no son parámetros de estrategia."""
import json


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
