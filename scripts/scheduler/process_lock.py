"""Exclusión de instancias del Scheduler mediante un bloqueo del sistema operativo."""
import os
from contextlib import contextmanager


class SchedulerLockUnavailable(RuntimeError):
    """Otra instancia tiene el bloqueo o no se pudo adquirir de forma segura."""


@contextmanager
def scheduler_process_lock(path):
    """Mantiene el bloqueo hasta cerrar el descriptor (también al morir el proceso).

    El fichero es permanente: su existencia no significa que haya un Scheduler
    activo. No borrarlo ni sustituirlo mientras un proceso lo utilice.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as handle:
        # Windows bloquea un rango de bytes. Inicializarlo sin truncar el fichero.
        handle.seek(0, os.SEEK_END)
        if handle.tell() == 0:
            handle.write(b'\0')
            handle.flush()
        handle.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise SchedulerLockUnavailable(
                'No se pudo adquirir el bloqueo del Scheduler (otra instancia o permisos)'
            ) from exc
        # Cerrar el descriptor libera el bloqueo también si el cuerpo falla.
        yield
