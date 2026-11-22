"""Conservacion por usuario y borrado compartido de resultados del historial.

La limpieza automatica requiere consentimiento explicito del usuario.
"""

from datetime import datetime

# Habilitacion tecnica. No borra nada sin autorizacion persistida por usuario.
RETENCION_AUTOMATICA_ACTIVA = True


def retencion_autorizada(config):
    """Solo consentimiento explicito guardado por el usuario; nunca por defecto."""
    if not isinstance(config, dict):
        return False
    valor = config.get('historial_retencion_autorizada')
    return valor is True or valor == 'True'


def validar_limite(valor):
    """No convertir silenciosamente valores invalidos en permisos de borrado."""
    if isinstance(valor, bool) or str(valor).strip() not in {str(n) for n in range(1, 11)}:
        raise ValueError("El limite del historial debe ser entero entre 1 y 10")
    return int(valor)


def seleccionar_tandas_obsoletas(tandas, limite, tanda_actual):
    """tandas: secuencia (id_estrategia, fecha_ultima_ejecucion).

    Solo se conservan las N tandas realmente mas recientes.
    El id actual debe existir, pero no tiene prioridad artificial sobre la fecha.
    Los empates se resuelven por identificador descendente.
    """
    limite = validar_limite(limite)
    if tanda_actual is None:
        raise ValueError("Falta la tanda recien guardada")
    ids = [id_tanda for id_tanda, _ in tandas]
    if len(ids) != len(set(ids)) or tanda_actual not in ids:
        raise ValueError("Lista de tandas inconsistente o tanda actual ausente")
    if any(fecha is None or not isinstance(fecha, datetime) for _, fecha in tandas):
        raise ValueError("Fechas de ejecucion no validas")
    ordenadas = sorted(tandas, key=lambda row: (row[1], row[0]), reverse=True)
    conservar = {id_tanda for id_tanda, _ in ordenadas[:limite]}
    return [id_tanda for id_tanda, _ in ordenadas if id_tanda not in conservar]


def vista_previa_conservacion(usuario_id, tanda_actual, limite):
    """Consulta solo tandas del usuario, sin modificar SQL."""
    from sqlalchemy import func
    from .database import db, ResultadoBacktest

    filas = db.session.query(
        ResultadoBacktest.id_estrategia,
        func.max(ResultadoBacktest.fecha_ejecucion),
    ).filter(ResultadoBacktest.usuario_id == usuario_id).group_by(
        ResultadoBacktest.id_estrategia,
    ).all()
    return seleccionar_tandas_obsoletas(filas, limite, tanda_actual)


def borrar_resultados_en_sesion(resultados, *, sesion):
    """Prepara el borrado ORM de resultados y trades, sin hacer commit.

    Lo usan los borrados manuales y, una vez autorizada, la retencion.
    Los graficos externos se limpian SOLO tras el commit desde el llamador.
    """
    from .database import Trade

    resultados = list(resultados)
    for resultado in resultados:
        # El ORM aplica cascade='all, delete-orphan'. Borrado explicito de
        # trades mantiene tambien la semantica de los endpoints existentes.
        sesion.query(Trade).filter(Trade.backtest_id == resultado.id).delete(synchronize_session=False)
        sesion.delete(resultado)
    return resultados


def aplicar_conservacion(usuario_id, tanda_actual, limite, *, confirmar=False):
    """Borrado transaccional protegido; no modifica otra cuenta.

    Exige que la tanda actual ya este guardada y autorizacion de activacion.
    No borra artefactos antes del commit.
    """
    if not confirmar or not RETENCION_AUTOMATICA_ACTIVA:
        raise RuntimeError('Conservacion automatica desactivada')
    if isinstance(usuario_id, bool) or not isinstance(usuario_id, int) or usuario_id < 1:
        raise ValueError('Usuario no valido')
    limite = validar_limite(limite)
    from .database import db, ResultadoBacktest
    from .routes.graph_cache import _remove_graph_artifacts_for_result
    from sqlalchemy import text
    import logging

    logger = logging.getLogger(__name__)
    try:
        # Serializa las limpiezas del mismo usuario en PostgreSQL.
        # El bloqueo termina al confirmar/revertir la transaccion.
        if db.session.get_bind().dialect.name == 'postgresql':
            db.session.execute(
                text('SELECT pg_advisory_xact_lock(:namespace, :uid)'),
                {'namespace': 18362026, 'uid': usuario_id},
            )
        obsoletas = vista_previa_conservacion(usuario_id, tanda_actual, limite)
        if not obsoletas:
            db.session.rollback()
            return []
        resultados = ResultadoBacktest.query.filter(
            ResultadoBacktest.usuario_id == usuario_id,
            ResultadoBacktest.id_estrategia.in_(obsoletas),
        ).all()
        if {r.id_estrategia for r in resultados} != set(obsoletas):
            raise RuntimeError('El historial cambio; se cancela la limpieza')
        borrar_resultados_en_sesion(resultados, sesion=db.session)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    for resultado in resultados:
        try:
            _remove_graph_artifacts_for_result(resultado)
        except Exception:
            # Un fallo en un archivo de cache no puede revertir el commit SQL.
            logger.exception('No se pudo limpiar grafico del resultado %s', resultado.id)
    return obsoletas
