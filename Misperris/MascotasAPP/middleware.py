import logging

from django.conf import settings
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import RequestDataTooBig
from django.db import InterfaceError, OperationalError
from django.http import JsonResponse
from django.middleware.csrf import CsrfViewMiddleware, get_token
from django.shortcuts import render
from django.utils import timezone

from MascotasAPI.sync import MAX_SYNC_FILE_SIZE
from MascotasAPP.forms import RegistroForm
from MascotasAPP.offline_queue import (
    OFFLINE_API_PATHS,
    store_offline_submission,
    try_sync_offline_submissions,
)
from MascotasAPP.offline_snapshot import load_adoptables_snapshot


logger = logging.getLogger(__name__)
_CONNECTION_ERRORS = (InterfaceError, OperationalError)


class OfflineDatabaseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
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
                        logger.warning(
                            'La solicitud de sincronización supera el límite de lectura.'
                        )
            return self.get_response(request)
        except _CONNECTION_ERRORS as exception:
            response = self.process_exception(request, exception)
            if response is None:
                raise
            return response

    def process_exception(self, request, exception):
        if not isinstance(exception, _CONNECTION_ERRORS):
            return None

        logger.warning(
            'No se pudo completar la solicitud %s %s (%s): %s',
            request.method,
            request.path,
            type(exception).__name__,
            exception,
        )
        is_api_request = request.path.startswith('/api/')
        is_auth_post = request.method == 'POST' and request.path in (
            '/cuenta/iniciar-sesion/',
            '/cuenta/registro/',
        )
        queued = False
        save_failed = False
        queue_validation_error = False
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
                    queue_validation_error = True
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
                detail = 'La solicitud quedó guardada para revisión.'
            elif queue_validation_error:
                detail = queue_error
            else:
                detail = 'No pudimos completar la solicitud en este momento.'
            return JsonResponse(
                {'detail': detail, 'encolado': queued},
                status=503,
            )

        if request.method == 'GET':
            return self.render_offline_page(request)

        return render(
            request,
            'errors/service_unavailable.html',
            {
                'queued': queued,
                'save_failed': save_failed,
                'auth_post': is_auth_post,
                'login_post': request.path == '/cuenta/iniciar-sesion/',
                'queue_error': queue_error,
            },
            status=503,
        )

    def render_offline_page(self, request):
        request.user = AnonymousUser()
        fallback_image_url = (
            f'{settings.MEDIA_URL}Mascotas/Dificultades_tecnicas.jpg'
        )

        if request.path == '/':
            response = render(
                request,
                'inicio/inicio.html',
                {
                    'mascotas': (),
                    'cantidad_clientes': None,
                    'cantidad_mascotas': None,
                    'hora_actual': timezone.localtime(),
                    'offline_mode': True,
                },
            )
        elif request.path == '/adoptables/':
            response = render(
                request,
                'mascotas/adoptables.html',
                {
                    'mascotas': load_adoptables_snapshot(),
                    'puede_solicitar': False,
                    'cliente_offline_id': '',
                    'fallback_image_url': fallback_image_url,
                    'solicitudes_pendientes': set(),
                    'es_admin_sitio': False,
                    'offline_mode': True,
                },
            )
        elif request.path == '/cuenta/iniciar-sesion/':
            response = render(
                request,
                'registration/login.html',
                {
                    'form': AuthenticationForm(request=request),
                    'next': request.GET.get('next', ''),
                },
            )
        elif request.path == '/cuenta/registro/':
            response = render(
                request,
                'registration/register.html',
                {'form': RegistroForm()},
            )
        else:
            response = render(request, 'errors/offline_page.html')

        get_token(request)
        csrf_middleware = CsrfViewMiddleware(lambda _request: None)
        return csrf_middleware.process_response(request, response)
