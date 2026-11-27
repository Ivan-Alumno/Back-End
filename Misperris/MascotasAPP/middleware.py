import logging

from django.core.exceptions import RequestDataTooBig
from django.db import InterfaceError, OperationalError
from django.http import JsonResponse
from django.shortcuts import render

from MascotasAPI.sync import MAX_SYNC_FILE_SIZE
from MascotasAPP.offline_queue import (
    OFFLINE_API_PATHS,
    store_offline_submission,
    try_sync_offline_submissions,
)


logger = logging.getLogger(__name__)
_CONNECTION_ERRORS = (InterfaceError, OperationalError)


class OfflineDatabaseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try_sync_offline_submissions()
        if request.path in OFFLINE_API_PATHS and request.method == 'POST':
            content_length = request.META.get('CONTENT_LENGTH')
            try:
                request_size = int(content_length) if content_length else None
            except ValueError:
                request_size = None
            if request_size is not None and request_size <= MAX_SYNC_FILE_SIZE:
                try:
                    request.body
                except RequestDataTooBig:
                    logger.warning('La solicitud de sincronización supera el límite de lectura.')
        return self.get_response(request)

    def process_exception(self, request, exception):
        if not isinstance(exception, _CONNECTION_ERRORS):
            return None

        is_api_request = request.path.startswith('/api/')
        queued = False
        save_failed = False
        queue_error = None
        if request.method == 'POST':
            if is_api_request and request.path not in OFFLINE_API_PATHS:
                save_failed = True
                queue_error = 'Esta ruta de la API no admite almacenamiento offline.'
            else:
                try:
                    store_offline_submission(request)
                    queued = True
                except ValueError as error:
                    save_failed = True
                    queue_error = str(error)
                    logger.warning(
                        'No se pudo validar el envío offline: %s',
                        error,
                    )
                except OSError:
                    save_failed = True
                    queue_error = (
                        'No se pudo escribir el envío en el almacenamiento local.'
                    )
                    logger.exception(
                        'No se pudo guardar localmente un envío de Misperris.'
                    )

        if is_api_request:
            if queued:
                detail = (
                    'La base de datos no está disponible. El envío quedó '
                    'guardado en la cola local para revisarlo cuando vuelva '
                    'la conexión.'
                )
            else:
                detail = (
                    'La base de datos no está disponible y el envío no quedó '
                    'guardado en la cola local.'
                )
                if queue_error:
                    detail = f'{detail} Motivo: {queue_error}'
            return JsonResponse(
                {'detail': detail, 'encolado': queued},
                status=503,
            )

        return render(
            request,
            'errors/service_unavailable.html',
            {'queued': queued, 'save_failed': save_failed},
            status=503,
        )
