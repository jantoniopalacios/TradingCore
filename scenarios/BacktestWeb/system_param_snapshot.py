"""Extrae valores de configuracion declarados por la estrategia."""

from datetime import date, datetime
from pathlib import Path


# Las referencias a datos, indicadores y otras estructuras del motor no
# representan parametros de configuracion. Solo se copian valores escalares
# o rutas/fechas, que se validan en los puntos de uso.
_CONFIG_VALUE_TYPES = (type(None), str, bool, int, float, date, datetime, Path)


def extract_system_parameters(system_class):
    """Lee solo parametros declarados en System, nunca objetos del motor.

    Los parametros recibidos por la web se incorporan despues de esta
    extraccion y se validan en sus respectivos puntos de uso.
    """
    result = {}
    for key, value in vars(system_class).items():
        if key.startswith("_") or isinstance(value, property) or callable(value):
            continue
        if not isinstance(value, _CONFIG_VALUE_TYPES):
            continue
        result[key] = value
    return result
