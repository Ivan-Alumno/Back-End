import json
import logging
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from django.conf import settings


logger = logging.getLogger(__name__)
_SNAPSHOT_SIZE = 3


def save_adoptables_snapshot(mascotas):
    snapshot = {
        'mascotas': [
            {
                'pk': mascota.pk,
                'offline_id': str(mascota.offline_id),
                'nombre': mascota.nombre,
                'raza': mascota.raza,
                'edad_formateada': mascota.edad_formateada,
                'estado_adopcion': mascota.estado_adopcion,
                'estado_display': mascota.get_estado_adopcion_display(),
                'descripcion': mascota.descripcion,
                'foto_url': mascota.foto.url if mascota.foto else '',
            }
            for mascota in mascotas[:_SNAPSHOT_SIZE]
        ],
    }
    snapshot_path = Path(settings.OFFLINE_ADOPTABLES_SNAPSHOT_PATH)
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)

    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode='w',
            encoding='utf-8',
            dir=snapshot_path.parent,
            suffix='.tmp',
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)
            json.dump(snapshot, temporary_file, ensure_ascii=False, indent=2)
        os.replace(temporary_path, snapshot_path)
    except OSError:
        if temporary_path and temporary_path.exists():
            try:
                temporary_path.unlink()
            except OSError:
                logger.exception('No se pudo limpiar la instantánea temporal.')
        raise


def load_adoptables_snapshot():
    snapshot_path = Path(settings.OFFLINE_ADOPTABLES_SNAPSHOT_PATH)
    try:
        with snapshot_path.open(encoding='utf-8') as snapshot_file:
            snapshot = json.load(snapshot_file)
    except FileNotFoundError:
        return []
    except (OSError, json.JSONDecodeError):
        logger.exception('No se pudo leer la instantánea de Adoptables.')
        return []

    if not isinstance(snapshot, dict) or not isinstance(
        snapshot.get('mascotas'),
        list,
    ):
        logger.error('La instantánea de Adoptables tiene un formato inválido.')
        return []

    return [
        mascota
        for mascota in snapshot['mascotas'][:_SNAPSHOT_SIZE]
        if isinstance(mascota, dict)
    ]
