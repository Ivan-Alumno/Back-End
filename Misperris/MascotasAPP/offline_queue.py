import json
import hashlib
import logging
import os
import tempfile
import uuid
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.db import DatabaseError, transaction
from django.utils import timezone

from MascotasAPI.sync import MAX_SYNC_FILE_SIZE, MAX_SYNC_RECORDS, SYNC_ENTITIES
from MascotasAPP.models import OfflineSubmission


logger = logging.getLogger(__name__)
_SENSITIVE_FIELD_PARTS = (
    'password',
    'passwd',
    'secret',
    'token',
    'csrf',
    'authorization',
    'credential',
    'api_key',
)
_API_CREATE_PATHS = {
    '/api/mascotas/': 'mascotas',
    '/api/clientes/': 'clientes',
    '/api/solicitudes-adopcion/': 'solicitudes_adopcion',
}
OFFLINE_API_PATHS = frozenset(_API_CREATE_PATHS) | {'/api/sync/'}


def _api_sync_payload(request):
    content_length = request.META.get('CONTENT_LENGTH')
    if content_length:
        try:
            request_size = int(content_length)
        except ValueError as error:
            raise ValueError('El tamaño de la solicitud no es válido.') from error
        if request_size > MAX_SYNC_FILE_SIZE:
            raise ValueError('El envío supera el máximo permitido de 1 MB.')

    content_type = request.META.get('CONTENT_TYPE', '')
    direct_entity = _API_CREATE_PATHS.get(request.path)
    if direct_entity:
        if not content_type.startswith('application/json'):
            raise ValueError(
                'La cola offline para las rutas CRUD solo admite JSON.'
            )
        try:
            payload = json.loads(request.body.decode('utf-8-sig'))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError('La solicitud no contiene JSON válido.') from error
        if (
            not isinstance(payload, dict)
            or 'entidad' in payload
            or 'registros' in payload
        ):
            raise ValueError(
                'Envía un único registro JSON a la ruta CRUD; para lotes usa /api/sync/.'
            )
        entity = direct_entity
        records = [payload]
    else:
        entity = request.GET.get('entidad')
        if content_type.startswith('multipart/form-data'):
            form_data = request.POST
            entity = form_data.get('entidad') or entity
            uploaded_file = request.FILES.get('archivo')
            if uploaded_file is None:
                raise ValueError('No se encontró el archivo JSON del envío.')
            if uploaded_file.size > MAX_SYNC_FILE_SIZE:
                raise ValueError('El archivo supera el máximo permitido de 1 MB.')
            try:
                payload = json.loads(uploaded_file.read().decode('utf-8-sig'))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ValueError('El archivo no contiene JSON válido.') from error
        elif content_type.startswith('application/json'):
            try:
                payload = json.loads(request.body.decode('utf-8-sig'))
            except (UnicodeDecodeError, json.JSONDecodeError) as error:
                raise ValueError('La solicitud no contiene JSON válido.') from error
        else:
            raise ValueError('El envío no usa un formato JSON compatible.')

        if isinstance(payload, dict):
            entity = payload.get('entidad') or entity
            records = payload.get('registros')
        else:
            records = payload

    if entity not in SYNC_ENTITIES:
        raise ValueError('La entidad del envío no es válida.')
    if not isinstance(records, list) or not records:
        raise ValueError('El JSON debe contener una lista no vacía de registros.')
    if len(records) > MAX_SYNC_RECORDS:
        raise ValueError(
            f'El máximo permitido es {MAX_SYNC_RECORDS} registros por carga.'
        )
    offline_ids = []
    for record in records:
        if not isinstance(record, dict) or not record.get('offline_id'):
            raise ValueError('Cada registro debe incluir un UUID offline_id.')
        try:
            offline_ids.append(str(uuid.UUID(str(record['offline_id']))))
        except (ValueError, TypeError, AttributeError) as error:
            raise ValueError('Cada offline_id debe ser un UUID válido.') from error
    if len(offline_ids) != len(set(offline_ids)):
        raise ValueError('El lote contiene offline_id duplicados.')
    if _contains_sensitive_field(records):
        raise ValueError('El lote contiene campos sensibles y no se guardó en cola.')

    return {
        'type': 'api_sync',
        'entidad': entity,
        'registros': records,
    }


def _contains_sensitive_field(value):
    if isinstance(value, dict):
        for key, nested_value in value.items():
            if any(part in str(key).lower() for part in _SENSITIVE_FIELD_PARTS):
                return True
            if _contains_sensitive_field(nested_value):
                return True
    elif isinstance(value, list):
        return any(_contains_sensitive_field(item) for item in value)
    return False


def _safe_payload(request):
    if request.path in OFFLINE_API_PATHS:
        return _api_sync_payload(request)

    fields = {
        key: values
        for key, values in request.POST.lists()
        if not any(part in key.lower() for part in _SENSITIVE_FIELD_PARTS)
    }
    uploads = [
        {
            'field': field_name,
            'filename': uploaded_file.name,
            'size': uploaded_file.size,
            'content_type': uploaded_file.content_type,
        }
        for field_name, uploaded_file in request.FILES.items()
    ]
    return {'fields': fields, 'uploads': uploads}


def store_offline_submission(request):
    queue_dir = Path(settings.OFFLINE_QUEUE_DIR)
    queue_dir.mkdir(parents=True, exist_ok=True)
    payload = _safe_payload(request)
    if payload.get('type') == 'api_sync':
        records = sorted(
            payload['registros'],
            key=lambda record: str(uuid.UUID(str(record['offline_id']))),
        )
        canonical_payload = json.dumps(
            {'entidad': payload['entidad'], 'registros': records},
            ensure_ascii=False,
            sort_keys=True,
            separators=(',', ':'),
        )
        batch_identity = hashlib.sha256(
            canonical_payload.encode('utf-8')
        ).hexdigest()
        submission_id = uuid.uuid5(
            uuid.NAMESPACE_URL,
            f"{request.path}:{batch_identity}",
        )
    else:
        submission_id = uuid.uuid4()

    destination = queue_dir / f'{submission_id}.json'
    if destination.exists():
        return

    record = {
        'id': str(submission_id),
        'received_at': timezone.now().isoformat(),
        'method': request.method,
        'path': request.path[:500],
        'payload': payload,
    }
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode='w',
            encoding='utf-8',
            dir=queue_dir,
            suffix='.tmp',
            delete=False,
        ) as temp_file:
            temp_path = temp_file.name
            json.dump(record, temp_file, ensure_ascii=False)
        try:
            os.link(temp_path, destination)
        except FileExistsError:
            return
    except OSError:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)
        raise
    finally:
        if temp_path and os.path.exists(temp_path):
            os.unlink(temp_path)


def sync_offline_submissions():
    queue_dir = Path(settings.OFFLINE_QUEUE_DIR)
    if not queue_dir.exists():
        return

    for path in sorted(queue_dir.glob('*.json')):
        with path.open('r', encoding='utf-8') as queue_file:
            record = json.load(queue_file)

        received_at = datetime.fromisoformat(record['received_at'])
        if timezone.is_naive(received_at):
            received_at = timezone.make_aware(received_at)

        with transaction.atomic():
            OfflineSubmission.objects.get_or_create(
                id=record['id'],
                defaults={
                    'received_at': received_at,
                    'method': record['method'],
                    'path': record['path'],
                    'payload': record['payload'],
                },
            )
        path.unlink()


def try_sync_offline_submissions():
    try:
        sync_offline_submissions()
    except (DatabaseError, OSError, ValueError, KeyError, TypeError):
        logger.exception('No se pudo transferir la cola local de Misperris a la base de datos.')
