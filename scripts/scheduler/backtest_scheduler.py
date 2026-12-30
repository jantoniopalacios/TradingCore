"""
backtest_scheduler.py – Scheduler automático de backtests por usuario.

Lee la configuración de cada usuario en la BD y programa la ejecución de su
estrategia a la frecuencia que corresponde a su intervalo de datos:

  1m / 2m / 5m / 15m / 30m / 60m / 1h / 90m  → cada N minutos
  1d                                            → lunes a viernes a las 20:00
  1wk                                           → cada lunes a las 09:00
  1mo                                           → el día 1 de cada mes a las 09:00

Solo se programan usuarios con `scheduler_activo=True`. El correo se envía
con el formato existente solo si está habilitado y hay destinatario.

Uso:
    python scripts/scheduler/backtest_scheduler.py
    python scripts/scheduler/backtest_scheduler.py --ahora        # ejecuta todos de inmediato y sale

Refresco de configuración:
    Cada 6 horas el scheduler re-lee la BD y actualiza los jobs automáticamente
    (no es necesario reiniciar si el usuario cambia su configuración o activa el Scheduler).
"""

import sys
import json
import logging
from logging.handlers import RotatingFileHandler
import argparse
import os
import time
from pathlib import Path
from datetime import datetime, timezone

from flask import Flask
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.executors.pool import ThreadPoolExecutor

# ---------------------------------------------------------------------------
# Path setup
# ---------------------------------------------------------------------------
project_root = Path(__file__).resolve().parents[2]
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from scenarios.BacktestWeb.Backtest import ejecutar_backtest
from scenarios.BacktestWeb.configuracion import BACKTESTING_BASE_DIR
from scenarios.BacktestWeb.database import Usuario, db
from scenarios.BacktestWeb.scheduler_preferences import (
    DAILY_SCHEDULER_HOUR, config_usuario, scheduler_activo, ultimo_cierre_diario,
)
from trading_engine.core.database_pg import DATABASE_URL
from scripts.scheduler.process_lock import SchedulerLockUnavailable, scheduler_process_lock

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logger = logging.getLogger("backtest_scheduler")


def _setup_logging():
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")

    log_dir = BACKTESTING_BASE_DIR / "logs"
    log_file_path = log_dir / "backtest_scheduler.log"

    has_console_handler = any(
        getattr(h, '_is_backtest_scheduler_console', False) for h in root_logger.handlers
    )
    if not has_console_handler:
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        console_handler._is_backtest_scheduler_console = True
        root_logger.addHandler(console_handler)

    has_file_handler = any(
        isinstance(h, logging.FileHandler) and Path(h.baseFilename) == log_file_path
        for h in root_logger.handlers
    )
    if not has_file_handler:
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_file_path,
            maxBytes=500 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

STATUS_FILE_PATH = project_root / "logs" / "backtest_scheduler_status.json"
PID_FILE_PATH = project_root / "logs" / "backtest_scheduler.pid"
LOCK_FILE_PATH = project_root / "logs" / "backtest_scheduler.lock"
ACTIVE_SCHEDULER = None
STATUS_STATE = {
    'scheduler': {
        'status': 'stopped',
        'started_at': None,
        'updated_at': None,
        'last_refresh_at': None,
        'message': 'Scheduler no iniciado',
    },
    'jobs': [],
    'runs': {},
}

# ---------------------------------------------------------------------------
# Flask / BD  (mismo DSN que la app principal)
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
db.init_app(app)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _es_verdadero(valor) -> bool:
    if isinstance(valor, bool):
        return valor
    return str(valor).strip().lower() in {'true', '1', 'yes'}


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def _snapshot_job(job) -> dict:
    next_run = getattr(job, 'next_run_time', None)
    return {
        'id': job.id,
        'name': job.name,
        'trigger': str(job.trigger),
        'next_run_time': str(next_run) if next_run is not None else None,
    }


def _read_status_file() -> dict:
    try:
        if STATUS_FILE_PATH.exists():
            raw = json.loads(STATUS_FILE_PATH.read_text(encoding='utf-8'))
            if isinstance(raw, dict):
                return raw
    except Exception:
        pass
    return {}


def _write_status_file() -> None:
    scheduler = ACTIVE_SCHEDULER
    existing = _read_status_file()

    if scheduler is not None:
        STATUS_STATE['jobs'] = [_snapshot_job(job) for job in scheduler.get_jobs()]
        scheduler_state = dict(STATUS_STATE.get('scheduler', {}))
        jobs_state = list(STATUS_STATE.get('jobs', []))
    else:
        # --ahora no tiene jobs APScheduler; conservar su estado propio,
        # no el estado general heredado de una ejecución anterior.
        scheduler_state = dict(STATUS_STATE.get('scheduler', {}))
        jobs_state = list(STATUS_STATE.get('jobs', []))

    existing_runs = existing.get('runs', {}) if isinstance(existing.get('runs'), dict) else {}
    merged_runs = dict(existing_runs)
    merged_runs.update(STATUS_STATE.get('runs', {}))

    scheduler_state['updated_at'] = _utc_now_iso()
    payload = {
        'scheduler': scheduler_state,
        'jobs': jobs_state,
        'runs': merged_runs,
    }

    STATUS_STATE['scheduler'] = scheduler_state
    STATUS_STATE['jobs'] = jobs_state
    STATUS_STATE['runs'] = merged_runs
    STATUS_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATUS_FILE_PATH.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding='utf-8',
    )


def _set_scheduler_status(status: str, message: str) -> None:
    STATUS_STATE['scheduler']['status'] = status
    STATUS_STATE['scheduler']['message'] = message
    if status == 'running' and STATUS_STATE['scheduler']['started_at'] is None:
        STATUS_STATE['scheduler']['started_at'] = _utc_now_iso()
    _write_status_file()


def _write_pid_file() -> None:
    PID_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    PID_FILE_PATH.write_text(str(os.getpid()), encoding='utf-8')


def _remove_pid_file() -> None:
    try:
        if PID_FILE_PATH.exists():
            PID_FILE_PATH.unlink()
    except Exception:
        pass


def _set_run_status(username: str, **fields) -> None:
    run_state = STATUS_STATE['runs'].setdefault(username, {})
    run_state.update(fields)
    _write_status_file()


def _trigger_para_intervalo(intervalo: str):
    """Devuelve el trigger de APScheduler adecuado al intervalo de datos."""
    mapa_minutos = {
        '1m':  1,
        '2m':  2,
        '5m':  5,
        '15m': 15,
        '30m': 30,
        '60m': 60,
        '1h':  60,
        '90m': 90,
    }
    if intervalo in mapa_minutos:
        return IntervalTrigger(minutes=mapa_minutos[intervalo])

    if intervalo == '1d':
        # Corte conservador para el piloto diario de mercados ya cerrados.
        return CronTrigger(day_of_week='mon-fri', hour=DAILY_SCHEDULER_HOUR, minute=0, timezone='Europe/Madrid')

    if intervalo == '1wk':
        # Cada lunes a las 09:00
        return CronTrigger(day_of_week='mon', hour=9, minute=0, timezone='Europe/Madrid')

    if intervalo == '1mo':
        # El día 1 de cada mes a las 09:00
        return CronTrigger(day=1, hour=9, minute=0, timezone='Europe/Madrid')

    logger.warning(f"Intervalo desconocido '{intervalo}'; se usará trigger diario ({DAILY_SCHEDULER_HOUR:02d}:00 L-V).")
    return CronTrigger(day_of_week='mon-fri', hour=DAILY_SCHEDULER_HOUR, minute=0, timezone='Europe/Madrid')


# ---------------------------------------------------------------------------
# Tarea por usuario
# ---------------------------------------------------------------------------

def _ejecutar_para_usuario(username: str) -> None:
    """Job que APScheduler llama para un usuario concreto."""
    logger.info(f"[{username}] Iniciando backtest programado")
    with app.app_context():
        usuario = Usuario.query.filter_by(username=username).first()
        if not usuario:
            logger.warning(f"[{username}] Usuario no encontrado en BD; saltando.")
            return

        config = config_usuario(usuario.config_actual)
        if not scheduler_activo(config):
            logger.info(f"[{username}] Scheduler desactivado o configuración inválida; saltando.")
            return

        destinatario = config.get('destinatario_email')
        destinatario = destinatario.strip() if isinstance(destinatario, str) else ''
        mail_requested = _es_verdadero(config.get('enviar_mail', False))
        enviar_mail = mail_requested and bool(destinatario)
        intervalo = config.get('intervalo', '1d')

        logger.info(f"[{username}] Ejecutando backtest (intervalo={intervalo}, correo={enviar_mail})")
        _set_run_status(
            username,
            status='running',
            intervalo=intervalo,
            destinatario=destinatario,
            started_at=_utc_now_iso(),
            finished_at=None,
            message='Backtest en ejecución',
            last_result_count=None,
            last_trade_count=None,
            last_error=None,
            mail_status='pending' if enviar_mail else ('error' if mail_requested else 'not_requested'),
        )
        try:
            opciones = {"scheduled_report": True}
            if intervalo == '1d':
                cutoff = ultimo_cierre_diario()
                opciones['daily_close_cutoff'] = cutoff
                logger.info(f"[{username}] Corte diario: {cutoff.isoformat()}")
            resultados_df, trades_df, _ = ejecutar_backtest({
                'user_mode':         username,
                'enviar_mail':       enviar_mail,
                'destinatario_email': destinatario,
            }, **opciones)
            if resultados_df is None or resultados_df.empty:
                logger.error(f"[{username}] Backtest finalizado con error (sin resultados).")
                _set_run_status(
                    username,
                    status='error',
                    finished_at=_utc_now_iso(),
                    message='Backtest finalizado con error (sin resultados)',
                    last_result_count=None,
                    last_trade_count=None,
                    last_error='Sin resultados',
                    mail_status='not_sent' if mail_requested else 'not_requested',
                )
            else:
                omitidos = resultados_df.attrs.get('skipped_symbols_count', 0)
                mail_status = 'not_requested'
                if mail_requested:
                    mail_status = 'sent' if enviar_mail and resultados_df.attrs.get('mail_status') == 'sent' else 'error'
                incidencias = []
                if omitidos:
                    incidencias.append(f'{omitidos} activos omitidos')
                if mail_status == 'error':
                    incidencias.append('Correo no confirmado')
                logger.info(
                    f"[{username}] Backtest {'parcial' if omitidos else 'completado'} "
                    f"(resultados={len(resultados_df)}, trades={0 if trades_df is None else len(trades_df)}, correo={mail_status})."
                )
                if mail_status == 'error':
                    logger.warning("[%s] Correo no confirmado; resultados del backtest conservados", username)
                _set_run_status(
                    username,
                    status='partial' if incidencias else 'ok',
                    finished_at=_utc_now_iso(),
                    message='Ciclo parcial' if incidencias else 'Backtest completado correctamente',
                    last_result_count=len(resultados_df),
                    last_trade_count=0 if trades_df is None else len(trades_df),
                    last_error='; '.join(incidencias) + '; revisar log' if incidencias else None,
                    mail_status=mail_status,
                )
        except Exception as exc:
            logger.exception(f"[{username}] Error ejecutando backtest: {exc}")
            _set_run_status(
                username,
                status='error',
                finished_at=_utc_now_iso(),
                message='Excepción ejecutando backtest',
                last_result_count=None,
                last_trade_count=None,
                last_error=str(exc),
                mail_status='not_sent' if mail_requested else 'not_requested',
            )


# ---------------------------------------------------------------------------
# Registro / refresco de jobs
# ---------------------------------------------------------------------------

def registrar_jobs(scheduler: BlockingScheduler, *, persist_status=True) -> None:
    """
    Lee todos los usuarios de la BD y crea (o actualiza) un job por cada uno
    que tenga scheduler_activo=True.
    Jobs de usuarios que ya no cumplen la condición son eliminados.
    """
    with app.app_context():
        usuarios = Usuario.query.all()
        usernames_activos = set()

        for usuario in usuarios:
            config = config_usuario(usuario.config_actual)
            intervalo = config.get('intervalo', '1d')

            job_id = f"backtest_{usuario.username}"

            if not scheduler_activo(config):
                if scheduler.get_job(job_id):
                    scheduler.remove_job(job_id)
                    logger.info(f"[{usuario.username}] Job eliminado (Scheduler desactivado).")
                continue

            trigger = _trigger_para_intervalo(intervalo)
            scheduler.add_job(
                func=_ejecutar_para_usuario,
                trigger=trigger,
                args=[usuario.username],
                id=job_id,
                name=f"Backtest {usuario.username} ({intervalo})",
                replace_existing=True,
            )
            job = scheduler.get_job(job_id)
            next_run = getattr(job, 'next_run_time', None)
            next_run_str = str(next_run) if next_run is not None else "pendiente (scheduler no iniciado)"
            logger.info(
                f"[{usuario.username}] Job programado | intervalo={intervalo} | próxima ejecución={next_run_str}"
            )
            usernames_activos.add(usuario.username)

    logger.info(f"Jobs activos tras registro: {len(usernames_activos)}")
    if persist_status:
        STATUS_STATE['scheduler']['last_refresh_at'] = _utc_now_iso()
        STATUS_STATE['scheduler']['message'] = f'Jobs activos: {len(usernames_activos)}'
        _write_status_file()


def _refrescar_jobs(scheduler: BlockingScheduler) -> None:
    """Job de mantenimiento: re-lee la BD y actualiza el scheduling sin reiniciar."""
    logger.info("Refrescando jobs desde BD...")
    registrar_jobs(scheduler)


def _crear_scheduler() -> BlockingScheduler:
    """Construye el scheduler con configuración segura para ejecución prolongada."""
    # Ejecución secuencial para evitar solapes entre usuarios.
    # Importante: la estrategia usa estado compartido de clase (System.*).
    executors = {
        'default': ThreadPoolExecutor(max_workers=1),
    }
    job_defaults = {
        'coalesce': True,
        'max_instances': 1,
        # Si el proceso estuvo parado o ocupado, toleramos un retraso razonable.
        'misfire_grace_time': 3600,
    }
    return BlockingScheduler(
        timezone='Europe/Madrid',
        executors=executors,
        job_defaults=job_defaults,
    )


def mostrar_estado_jobs() -> None:
    """Muestra por consola los jobs que quedarían programados en este momento."""
    logger.info("Modo --estado: construyendo jobs desde la configuración actual de BD.")
    scheduler = _crear_scheduler()
    registrar_jobs(scheduler, persist_status=False)

    jobs = scheduler.get_jobs()
    print("\n=== ESTADO DEL SCHEDULER ===")
    print(f"Jobs programados: {len(jobs)}")

    if not jobs:
        print("No hay jobs activos (revisa scheduler_activo en cada usuario).")
        return

    for idx, job in enumerate(jobs, start=1):
        next_run = getattr(job, 'next_run_time', None)
        next_run_str = str(next_run) if next_run is not None else "pendiente (scheduler no iniciado)"
        print(f"{idx}. id={job.id}")
        print(f"   nombre={job.name}")
        print(f"   trigger={job.trigger}")
        print(f"   proxima_ejecucion={next_run_str}")


def mostrar_dashboard(refresh_seconds: int = 5) -> None:
    """Muestra un cuadro de mando en consola leyendo el JSON de estado."""
    if not STATUS_FILE_PATH.exists():
        print(f"No existe estado aún: {STATUS_FILE_PATH}")
        print("Arranca primero el scheduler continuo para generar el fichero de estado.")
        return

    try:
        while True:
            raw = json.loads(STATUS_FILE_PATH.read_text(encoding='utf-8'))
            os.system('cls' if os.name == 'nt' else 'clear')
            scheduler_state = raw.get('scheduler', {})
            jobs = raw.get('jobs', [])
            runs = raw.get('runs', {})

            print("=== DASHBOARD SCHEDULER ===")
            print(f"Estado: {scheduler_state.get('status')} | Mensaje: {scheduler_state.get('message')}")
            print(f"Iniciado: {scheduler_state.get('started_at')}")
            print(f"Ultima actualizacion: {scheduler_state.get('updated_at')}")
            print(f"Ultimo refresco jobs: {scheduler_state.get('last_refresh_at')}")
            print()
            print(f"Jobs activos: {len(jobs)}")
            for idx, job in enumerate(jobs, start=1):
                print(f"{idx}. {job.get('name')} | trigger={job.get('trigger')} | next={job.get('next_run_time')}")

            print()
            print(f"Ejecuciones registradas: {len(runs)}")
            for username, run_state in sorted(runs.items()):
                print(
                    f"- {username}: status={run_state.get('status')} | intervalo={run_state.get('intervalo')} "
                    f"| inicio={run_state.get('started_at')} | fin={run_state.get('finished_at')} "
                    f"| resultados={run_state.get('last_result_count')} | trades={run_state.get('last_trade_count')}"
                )
                if run_state.get('last_error'):
                    print(f"  error={run_state.get('last_error')}")

            print()
            print(f"Estado JSON: {STATUS_FILE_PATH}")
            print("Ctrl+C para salir")
            time.sleep(refresh_seconds)
    except KeyboardInterrupt:
        print("Dashboard detenido.")


# ---------------------------------------------------------------------------
# Ejecución inmediata (modo --ahora)
# ---------------------------------------------------------------------------

def ejecutar_todos_ahora() -> None:
    """Ejecuta el backtest de todos los usuarios elegibles de inmediato y termina."""
    logger.info("Modo --ahora: ejecutando todos los usuarios de forma inmediata.")
    with app.app_context():
        usuarios = Usuario.query.all()
        for usuario in usuarios:
            if scheduler_activo(usuario.config_actual):
                _ejecutar_para_usuario(usuario.username)
    logger.info("Ejecución inmediata completada.")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _run_continuo() -> None:
    global ACTIVE_SCHEDULER
    logger.info("=== Iniciando backtest_scheduler (modo continuo) ===")
    scheduler = _crear_scheduler()
    ACTIVE_SCHEDULER = scheduler
    _set_scheduler_status('starting', 'Arrancando scheduler')
    registrar_jobs(scheduler)

    scheduler.add_job(
        func=_refrescar_jobs,
        trigger=IntervalTrigger(hours=6),
        args=[scheduler],
        id='_refresh_jobs',
        name='Refresco de configuración de usuarios',
    )

    def _on_scheduler_started(event):
        _set_scheduler_status('running', 'Scheduler activo')

    from apscheduler.events import EVENT_SCHEDULER_STARTED
    scheduler.add_listener(_on_scheduler_started, EVENT_SCHEDULER_STARTED)
    logger.info("Scheduler activo. Ctrl+C para detener.")
    scheduler.start()


def _run_with_pid(immediate: bool) -> None:
    """Solo se llama tras adquirir el bloqueo exclusivo de ejecución."""
    global ACTIVE_SCHEDULER
    try:
        _write_pid_file()
        if immediate:
            _set_scheduler_status('running', 'Ejecución inmediata')
            ejecutar_todos_ahora()
        else:
            _run_continuo()
        _set_scheduler_status('stopped', 'Scheduler detenido')
        logger.info("Scheduler detenido.")
    except (KeyboardInterrupt, SystemExit):
        _set_scheduler_status('stopped', 'Scheduler detenido')
        logger.info("Scheduler detenido.")
    except Exception as exc:
        _set_scheduler_status('crashed', f'Error inesperado: {exc}')
        logger.exception("Scheduler terminó con error.")
        raise
    finally:
        _remove_pid_file()
        ACTIVE_SCHEDULER = None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Scheduler automático de backtests por usuario.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--ahora', action='store_true',
                       help="Ejecuta los usuarios elegibles de inmediato y termina.")
    modes.add_argument('--estado', action='store_true',
                       help="Muestra los jobs previstos sin modificar el estado operativo.")
    modes.add_argument('--dashboard', action='store_true',
                       help="Lee el estado del scheduler.")
    args = parser.parse_args(argv)

    if args.estado:
        mostrar_estado_jobs()
        return 0
    if args.dashboard:
        mostrar_dashboard()
        return 0

    try:
        # Continuo y --ahora comparten bloqueo; un competidor no toca PID,
        # estado JSON ni archivos de log del proceso propietario.
        with scheduler_process_lock(LOCK_FILE_PATH):
            _setup_logging()
            _run_with_pid(args.ahora)
    except SchedulerLockUnavailable as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
