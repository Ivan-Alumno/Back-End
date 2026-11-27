import json

from django.db import IntegrityError
from django.db.models import ProtectedError
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from MascotasAPI.permissions import IsAPIAdmin
from MascotasAPI.serializers import (
    ClientesSerializer,
    MascotasSerializer,
    SolicitudAdopcionSerializer,
)
from MascotasAPP.models import Clientes, Mascotas, SolicitudAdopcion
from MascotasAPI.sync import (
    MAX_SYNC_FILE_SIZE,
    MAX_SYNC_RECORDS,
    SYNC_ENTITIES,
    create_sync_records,
)


class ProtectedDeleteError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'El registro tiene dependencias y no se puede eliminar.'
    default_code = 'protected_delete'


class ProtectedDeleteMixin:
    def perform_destroy(self, instance):
        try:
            instance.delete()
        except ProtectedError as error:
            raise ProtectedDeleteError() from error


class MascotasViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    queryset = Mascotas.objects.select_related('adoptado_por').all()
    serializer_class = MascotasSerializer
    permission_classes = (IsAPIAdmin,)


class ClientesViewSet(ProtectedDeleteMixin, viewsets.ModelViewSet):
    queryset = Clientes.objects.all()
    serializer_class = ClientesSerializer
    permission_classes = (IsAPIAdmin,)


class SolicitudAdopcionViewSet(viewsets.ModelViewSet):
    queryset = SolicitudAdopcion.objects.select_related(
        'cliente',
        'mascota',
    ).all()
    serializer_class = SolicitudAdopcionSerializer
    permission_classes = (IsAPIAdmin,)


def _read_sync_payload(request):
    content_length = request.META.get('CONTENT_LENGTH')
    if content_length:
        try:
            request_size = int(content_length)
        except ValueError as error:
            raise ValidationError({
                'detail': 'El tamaño de la solicitud no es válido.',
            }) from error
        if request_size > MAX_SYNC_FILE_SIZE:
            raise ValidationError({
                'detail': 'El archivo no puede superar 1 MB.',
            })

    form_data = request.data
    uploaded_file = request.FILES.get('archivo')
    form_entity = form_data.get('entidad') if hasattr(form_data, 'get') else None

    if uploaded_file is not None:
        if uploaded_file.size > MAX_SYNC_FILE_SIZE:
            raise ValidationError({'archivo': 'El archivo no puede superar 1 MB.'})
        try:
            payload = json.loads(uploaded_file.read().decode('utf-8-sig'))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValidationError({
                'archivo': 'El archivo debe contener JSON válido codificado en UTF-8.',
            }) from error
    else:
        payload = form_data

    entity = request.query_params.get('entidad') or form_entity
    if isinstance(payload, dict):
        entity = payload.get('entidad') or entity
        records = payload.get('registros')
    else:
        records = payload

    if entity not in SYNC_ENTITIES:
        raise ValidationError({
            'entidad': (
                'Indica una entidad válida: mascotas, clientes o '
                'solicitudes_adopcion.'
            ),
        })
    if not isinstance(records, list) or not records:
        raise ValidationError({
            'registros': 'Envía una lista no vacía de registros JSON.',
        })
    if len(records) > MAX_SYNC_RECORDS:
        raise ValidationError({
            'registros': f'El máximo permitido es {MAX_SYNC_RECORDS} registros por carga.',
        })
    return entity, records


@api_view(['POST'])
@parser_classes([JSONParser, MultiPartParser, FormParser])
@permission_classes([IsAPIAdmin])
def sincronizar_registros(request):
    entity, records = _read_sync_payload(request)
    try:
        created_records = create_sync_records(entity, records)
    except IntegrityError:
        return Response(
            {'detail': 'La carga entra en conflicto con datos existentes.'},
            status=status.HTTP_409_CONFLICT,
        )

    return Response(
        {
            'entidad': entity,
            'insertados': len(created_records),
            'ids': [record.pk for record in created_records],
        },
        status=status.HTTP_201_CREATED,
    )