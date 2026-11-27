from django.db import transaction
from django.db.models.functions import Lower
from rest_framework.exceptions import ValidationError

from MascotasAPP.models import Clientes, Mascotas, SolicitudAdopcion
from MascotasAPI.serializers import (
    ClientesSerializer,
    MascotasSerializer,
    SolicitudAdopcionSerializer,
)


MAX_SYNC_FILE_SIZE = 1_048_576
MAX_SYNC_RECORDS = 100
SYNC_ENTITIES = {
    'mascotas': MascotasSerializer,
    'clientes': ClientesSerializer,
    'solicitudes_adopcion': SolicitudAdopcionSerializer,
}


def create_sync_records(entity, records):
    if entity not in SYNC_ENTITIES:
        raise ValidationError({
            'entidad': 'La entidad de la carga no es válida.',
        })
    if not isinstance(records, list) or not records:
        raise ValidationError({
            'registros': 'Envía una lista no vacía de registros JSON.',
        })
    if len(records) > MAX_SYNC_RECORDS:
        raise ValidationError({
            'registros': f'El máximo permitido es {MAX_SYNC_RECORDS} registros por carga.',
        })
    if any(
        not isinstance(record, dict) or not record.get('offline_id')
        for record in records
    ):
        raise ValidationError({
            'offline_id': (
                'Cada registro sincronizado debe incluir un UUID offline_id '
                'estable para evitar duplicados.'
            ),
        })

    serializer = SYNC_ENTITIES[entity](data=records, many=True)
    serializer.is_valid(raise_exception=True)
    validated_records = serializer.validated_data
    offline_ids = [record['offline_id'] for record in validated_records]
    if len(offline_ids) != len(set(offline_ids)):
        raise ValidationError({
            'offline_id': 'El lote contiene IDs de sincronización duplicados.',
        })

    with transaction.atomic():
        model = SYNC_ENTITIES[entity].Meta.model
        if model.objects.filter(offline_id__in=offline_ids).exists():
            raise ValidationError({
                'offline_id': (
                    'Uno o más registros de este lote ya fueron sincronizados.'
                ),
            })

        if entity == 'clientes':
            emails = [record['correo'].casefold() for record in validated_records]
            if len(emails) != len(set(emails)):
                raise ValidationError({
                    'correo': 'El lote contiene correos de cliente duplicados.',
                })
            existing_emails = model.objects.annotate(
                normalized_email=Lower('correo'),
            ).filter(normalized_email__in=emails)
            if existing_emails.exists():
                raise ValidationError({
                    'correo': (
                        'Uno o más correos ya pertenecen a clientes registrados.'
                    ),
                })

        if entity == 'solicitudes_adopcion':
            request_pairs = [
                (record['cliente'].pk, record['mascota'].pk)
                for record in validated_records
            ]
            if len(request_pairs) != len(set(request_pairs)):
                raise ValidationError({
                    'registros': (
                        'El lote contiene solicitudes pendientes duplicadas '
                        'para el mismo cliente y mascota.'
                    ),
                })

        return serializer.save()
