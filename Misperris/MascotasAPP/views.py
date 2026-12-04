from functools import wraps
import base64
import copy
import json
import logging

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import identify_hasher
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_http_methods
from rest_framework.exceptions import ValidationError as DRFValidationError

from MascotasAPI.sync import create_sync_records
from MascotasAPP.forms import ClienteGestionForm, MascotaGestionForm, RegistroForm
from MascotasAPP.models import Clientes, Mascotas, OfflineSubmission, SolicitudAdopcion
from MascotasAPP.offline_snapshot import save_adoptables_snapshot
from MascotasAPP.permissions import is_site_admin
from MascotasAPP.validators import validate_email_domain_suffix


logger = logging.getLogger(__name__)


def _update_adoptables_snapshot(mascotas):
    try:
        save_adoptables_snapshot(mascotas)
    except OSError:
        logger.exception('No se pudo actualizar la instantánea de Adoptables.')


def inicio(request):
    mascotas = list(Mascotas.objects.order_by('-añadido')[:6])
    _update_adoptables_snapshot(mascotas[:3])
    return render(request, 'inicio/inicio.html', {
        'mascotas': mascotas,
        'cantidad_clientes': Clientes.objects.count(),
        'cantidad_mascotas': Mascotas.objects.count(),
        'hora_actual': timezone.localtime(),
    })


def adoptables(request):
    mascotas = list(Mascotas.objects.all())
    mascotas_recientes = sorted(
        mascotas,
        key=lambda mascota: mascota.añadido,
        reverse=True,
    )[:3]
    _update_adoptables_snapshot(mascotas_recientes)

    cliente = Clientes.objects.filter(usuario=request.user).first() if request.user.is_authenticated else None
    solicitudes_pendientes = set()
    if cliente:
        solicitudes_pendientes = set(
            SolicitudAdopcion.objects.filter(
                cliente=cliente,
                estado='pendiente',
            ).values_list('mascota_id', flat=True)
        )
    return render(request, 'mascotas/adoptables.html', {
        'mascotas': mascotas,
        'puede_solicitar': cliente is not None,
        'cliente_offline_id': cliente.offline_id if cliente else '',
        'fallback_image_url': (
            f'{settings.MEDIA_URL}Mascotas/Dificultades_tecnicas.jpg'
        ),
        'solicitudes_pendientes': solicitudes_pendientes,
        'es_admin_sitio': is_site_admin(request.user),
    })


def registro(request):
    if request.user.is_authenticated:
        return redirect('inicio')
    form = RegistroForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
                login(request, user)
        except IntegrityError:
            form.add_error(None, 'No se pudo crear la cuenta. Comprueba que el usuario y el correo no estén registrados.')
        else:
            messages.success(request, 'Tu cuenta fue creada. Ya puedes solicitar adopciones.')
            return redirect('adoptables')
    return render(request, 'registration/register.html', {'form': form})


@login_required
@require_POST
def solicitar_adopcion(request, mascota_id):
    cliente = Clientes.objects.filter(usuario=request.user).first()
    if cliente is None:
        messages.error(request, 'Tu cuenta no tiene un perfil de cliente para solicitar adopciones.')
        return redirect('adoptables')

    try:
        with transaction.atomic():
            mascota = Mascotas.objects.select_for_update().get(pk=mascota_id)
            if mascota.estado_adopcion != 'disponible' or mascota.adoptado_por_id:
                messages.error(request, 'Esta mascota ya no está disponible.')
                return redirect('adoptables')
            solicitud_activa = SolicitudAdopcion.objects.filter(
                cliente=cliente,
                mascota=mascota,
                estado='pendiente',
            ).exists()
            if solicitud_activa:
                messages.info(request, 'Ya tienes una solicitud pendiente para esta mascota.')
                return redirect('adoptables')
            SolicitudAdopcion.objects.create(cliente=cliente, mascota=mascota)
    except Mascotas.DoesNotExist as error:
        raise Http404('No existe esa mascota.') from error

    messages.success(request, 'Tu solicitud fue enviada al administrador.')
    return redirect('adoptables')


def site_admin_required(view_func):
    @login_required(login_url='login')
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not is_site_admin(request.user):
            messages.warning(
                request,
                'No tienes permisos para acceder al área de administración.',
            )
            return redirect('inicio')
        return view_func(request, *args, **kwargs)

    return wrapped


@site_admin_required
def gestion_inicio(request):
    solicitudes = SolicitudAdopcion.objects.select_related(
        'cliente',
        'mascota',
    ).order_by('estado', '-solicitada')
    return render(request, 'gestion/dashboard.html', {
        'solicitudes': solicitudes,
        'solicitudes_pendientes': solicitudes.filter(estado='pendiente'),
        'cantidad_clientes': Clientes.objects.count(),
        'cantidad_mascotas': Mascotas.objects.count(),
        'cantidad_pendientes': solicitudes.filter(estado='pendiente').count(),
    })


@site_admin_required
def gestion_envios_pendientes(request):
    submissions = [
        {
            'submission': submission,
            'formatted_payload': json.dumps(
                _payload_for_display(submission.payload),
                ensure_ascii=False,
                indent=2,
            ),
        }
        for submission in OfflineSubmission.objects.filter(estado='pendiente')
    ]
    return render(request, 'gestion/offline_submissions.html', {
        'submissions': submissions,
    })


def _payload_for_display(payload):
    display_payload = copy.deepcopy(payload)
    if not isinstance(display_payload, dict):
        return display_payload
    if 'password_hash' in display_payload:
        display_payload['password_hash'] = '[contraseña protegida]'
    for upload in display_payload.get('uploads', []):
        if 'content_base64' in upload:
            upload['content_base64'] = (
                f"[contenido de archivo guardado: {upload.get('size', 0)} bytes]"
            )
    return display_payload


def _import_web_registration(payload):
    fields = payload.get('fields')
    password_hash = payload.get('password_hash')
    required_fields = {
        'username',
        'correo',
        'nombre',
        'apellido_paterno',
        'apellido_materno',
        'telefono',
        'direccion',
    }
    if (
        not isinstance(fields, dict)
        or not required_fields.issubset(fields)
        or not all(isinstance(fields[name], str) for name in required_fields)
        or not isinstance(password_hash, str)
    ):
        raise ValidationError('El JSON del registro está incompleto.')

    try:
        identify_hasher(password_hash)
        validate_email_domain_suffix(fields['correo'])
    except (KeyError, ValidationError, ValueError) as error:
        raise ValidationError('El JSON del registro no es válido.') from error

    user_model = get_user_model()
    email = fields['correo'].strip()
    if user_model.objects.filter(username=fields['username']).exists():
        raise ValidationError('Ese nombre de usuario ya está registrado.')
    if (
        user_model.objects.filter(email__iexact=email).exists()
        or Clientes.objects.filter(correo__iexact=email).exists()
    ):
        raise ValidationError('Ese correo ya está asociado a una cuenta.')

    user = user_model(
        username=fields['username'],
        email=email,
    )
    user.password = password_hash
    user.full_clean()
    user.save()

    cliente = Clientes(
        usuario=user,
        nombre=fields['nombre'],
        apellido_paterno=fields['apellido_paterno'],
        apellido_materno=fields.get('apellido_materno', ''),
        correo=email,
        telefono=fields['telefono'],
        direccion=fields['direccion'],
    )
    cliente.full_clean()
    cliente.save()


def _import_web_adoption_request(payload):
    try:
        cliente = Clientes.objects.get(
            offline_id=payload['cliente_offline_id'],
        )
        mascota = Mascotas.objects.get(
            offline_id=payload['mascota_offline_id'],
        )
    except (KeyError, Clientes.DoesNotExist, Mascotas.DoesNotExist) as error:
        raise ValidationError(
            'No se encontró el cliente o la mascota de esta solicitud.'
        ) from error

    if mascota.estado_adopcion != 'disponible' or mascota.adoptado_por_id:
        raise ValidationError('La mascota ya no está disponible.')
    if SolicitudAdopcion.objects.filter(
        cliente=cliente,
        mascota=mascota,
        estado='pendiente',
    ).exists():
        raise ValidationError(
            'Ya existe una solicitud pendiente para esta pareja cliente-mascota.'
        )
    SolicitudAdopcion.objects.create(cliente=cliente, mascota=mascota)


def _import_web_admin_form(payload):
    entity = payload.get('entidad')
    action = payload.get('accion')
    fields = payload.get('fields')
    if entity not in ('mascotas', 'clientes') or not isinstance(fields, dict):
        raise ValidationError('El JSON del formulario administrativo no es válido.')

    model, form_class = (
        (Mascotas, MascotaGestionForm)
        if entity == 'mascotas'
        else (Clientes, ClienteGestionForm)
    )
    instance = None
    if action == 'editar':
        instance = model.objects.filter(pk=payload.get('registro_id')).first()
        if instance is None:
            raise ValidationError('El registro que se quiere editar ya no existe.')
    elif action != 'crear':
        raise ValidationError('La acción del formulario administrativo no es válida.')

    uploaded_files = {}
    try:
        for upload in payload.get('uploads', []):
            contents = base64.b64decode(
                upload['content_base64'],
                validate=True,
            )
            uploaded_files[upload['field']] = SimpleUploadedFile(
                upload['filename'],
                contents,
                content_type=upload.get('content_type') or 'application/octet-stream',
            )
    except (KeyError, TypeError, ValueError) as error:
        raise ValidationError('No se pudo reconstruir un archivo adjunto.') from error

    form = form_class(
        data=fields,
        files=uploaded_files,
        instance=instance,
    )
    if not form.is_valid():
        raise ValidationError(form.errors)
    form.save()


def _import_web_admin_action(payload):
    entity = payload.get('entidad')
    action = payload.get('accion')
    record_id = payload.get('registro_id')

    if entity in ('mascotas', 'clientes') and action == 'eliminar':
        model = Mascotas if entity == 'mascotas' else Clientes
        instance = model.objects.filter(pk=record_id).first()
        if instance is None:
            raise ValidationError('El registro que se quiere eliminar ya no existe.')
        try:
            instance.delete()
        except ProtectedError as error:
            raise ValidationError(
                'El registro tiene dependencias y no se puede eliminar.'
            ) from error
        return

    if entity == 'solicitudes_adopcion' and action in ('aprobar', 'rechazar'):
        solicitud = SolicitudAdopcion.objects.select_related(
            'cliente',
            'mascota',
        ).filter(pk=record_id).first()
        if solicitud is None:
            raise ValidationError('La solicitud ya no existe.')
        if solicitud.estado != 'pendiente':
            raise ValidationError('La solicitud ya fue procesada.')
        if action == 'rechazar':
            solicitud.estado = 'rechazada'
            solicitud.save(update_fields=('estado',))
            return

        mascota = Mascotas.objects.select_for_update().filter(
            pk=solicitud.mascota_id,
        ).first()
        if mascota is None:
            raise ValidationError('La mascota de la solicitud ya no existe.')
        if mascota.estado_adopcion != 'disponible' or mascota.adoptado_por_id:
            raise ValidationError('La mascota ya no está disponible.')
        mascota.adoptado_por = solicitud.cliente
        mascota.estado_adopcion = 'adoptado'
        mascota.save(update_fields=('adoptado_por', 'estado_adopcion'))
        solicitud.estado = 'aprobada'
        solicitud.save(update_fields=('estado',))
        return

    raise ValidationError('La acción administrativa offline no es válida.')


@site_admin_required
@require_POST
def gestionar_envio_pendiente(request, submission_id, accion):
    if accion not in ('guardar', 'descartar'):
        raise Http404('Acción no válida.')

    submission = get_object_or_404(
        OfflineSubmission,
        pk=submission_id,
        estado='pendiente',
    )

    payload = submission.payload if isinstance(submission.payload, dict) else {}
    if accion == 'guardar' and payload.get('type') == 'api_sync':
        try:
            with transaction.atomic():
                created_records = create_sync_records(
                    payload.get('entidad'),
                    payload.get('registros'),
                )
                submission.estado = 'guardada'
                submission.reviewed_at = timezone.now()
                submission.reviewed_by = request.user
                submission.save(update_fields=(
                    'estado',
                    'reviewed_at',
                    'reviewed_by',
                ))
        except DRFValidationError as error:
            messages.error(request, f'No se pudo importar el lote: {error.detail}')
            return redirect('gestion_envios_pendientes')
        except IntegrityError:
            messages.error(
                request,
                'El lote entra en conflicto con datos existentes y no se importó.',
            )
            return redirect('gestion_envios_pendientes')

        messages.success(
            request,
            f'Se importaron {len(created_records)} registros del lote.',
        )
        return redirect('gestion_envios_pendientes')

    if accion == 'guardar' and payload.get('type') in {
        'web_registration',
        'web_adoption_request',
        'web_admin_form',
        'web_admin_action',
    }:
        try:
            with transaction.atomic():
                if payload['type'] == 'web_registration':
                    _import_web_registration(payload)
                    success_message = 'La cuenta y el perfil cliente fueron creados.'
                elif payload['type'] == 'web_adoption_request':
                    _import_web_adoption_request(payload)
                    success_message = 'La solicitud de adopción fue importada.'
                elif payload['type'] == 'web_admin_form':
                    _import_web_admin_form(payload)
                    success_message = 'Los cambios del formulario fueron importados.'
                else:
                    _import_web_admin_action(payload)
                    success_message = 'La acción administrativa fue aplicada.'
                submission.estado = 'guardada'
                submission.reviewed_at = timezone.now()
                submission.reviewed_by = request.user
                submission.save(update_fields=(
                    'estado',
                    'reviewed_at',
                    'reviewed_by',
                ))
        except (ValidationError, IntegrityError) as error:
            messages.error(request, f'No se pudo importar el envío: {error}')
            return redirect('gestion_envios_pendientes')

        messages.success(request, success_message)
        return redirect('gestion_envios_pendientes')

    submission.estado = 'guardada' if accion == 'guardar' else 'descartada'
    submission.reviewed_at = timezone.now()
    submission.reviewed_by = request.user
    if accion == 'descartar':
        submission.payload = {}
    submission.save(update_fields=(
        'estado',
        'reviewed_at',
        'reviewed_by',
        'payload',
    ))
    if accion == 'guardar':
        if payload.get('type') in ('web_request', 'web_login_attempt'):
            messages.success(
                request,
                'El envío quedó marcado como revisado; no se ejecutó automáticamente.',
            )
        else:
            messages.success(request, 'El envío quedó guardado en la base de datos.')
    else:
        messages.success(request, 'El envío fue descartado y sus datos se eliminaron.')
    return redirect('gestion_envios_pendientes')


@site_admin_required
def gestion_clientes(request):
    clientes = Clientes.objects.order_by('apellido_paterno', 'nombre')
    return render(request, 'gestion/clientes.html', {'clientes': clientes})


@site_admin_required
@require_http_methods(['GET', 'POST'])
def gestion_cliente_form(request, cliente_id=None):
    cliente = get_object_or_404(Clientes, pk=cliente_id) if cliente_id else None
    form = ClienteGestionForm(request.POST or None, instance=cliente)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Cliente guardado correctamente.')
        return redirect('gestion_clientes')
    return render(request, 'gestion/record_form.html', {
        'form': form,
        'titulo': 'Editar cliente' if cliente else 'Añadir cliente',
        'volver_url': 'gestion_clientes',
    })


@site_admin_required
@require_POST
def gestion_cliente_eliminar(request, cliente_id):
    cliente = get_object_or_404(Clientes, pk=cliente_id)
    try:
        cliente.delete()
    except ProtectedError:
        messages.error(request, 'No se puede eliminar este cliente porque tiene mascotas adoptadas o solicitudes registradas.')
    else:
        messages.success(request, 'Cliente eliminado correctamente.')
    return redirect('gestion_clientes')


@site_admin_required
def gestion_mascotas(request):
    mascotas = Mascotas.objects.select_related('adoptado_por').order_by('nombre')
    return render(request, 'gestion/mascotas.html', {'mascotas': mascotas})


@site_admin_required
@require_http_methods(['GET', 'POST'])
def gestion_mascota_form(request, mascota_id=None):
    mascota = get_object_or_404(Mascotas, pk=mascota_id) if mascota_id else None
    form = MascotaGestionForm(request.POST or None, request.FILES or None, instance=mascota)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Mascota guardada correctamente.')
        return redirect('gestion_mascotas')
    return render(request, 'gestion/record_form.html', {
        'form': form,
        'titulo': 'Editar mascota' if mascota else 'Añadir mascota',
        'volver_url': 'gestion_mascotas',
    })


@site_admin_required
@require_POST
def gestion_mascota_eliminar(request, mascota_id):
    mascota = get_object_or_404(Mascotas, pk=mascota_id)
    try:
        mascota.delete()
    except ProtectedError:
        messages.error(request, 'No se puede eliminar esta mascota porque tiene solicitudes de adopción.')
    else:
        messages.success(request, 'Mascota eliminada correctamente.')
    return redirect('gestion_mascotas')


@site_admin_required
@require_POST
def gestionar_solicitud(request, solicitud_id, accion):
    if accion not in ('aprobar', 'rechazar'):
        raise Http404('Acción no válida.')

    if accion == 'rechazar':
        with transaction.atomic():
            solicitud = get_object_or_404(
                SolicitudAdopcion.objects.select_for_update(),
                pk=solicitud_id,
            )
            if solicitud.estado != 'pendiente':
                messages.info(request, 'La solicitud ya fue procesada.')
            else:
                solicitud.estado = 'rechazada'
                solicitud.save(update_fields=('estado',))
                messages.success(request, 'Solicitud rechazada.')
        return redirect('gestion_inicio')

    with transaction.atomic():
        solicitud = get_object_or_404(SolicitudAdopcion, pk=solicitud_id)
        mascota = get_object_or_404(
            Mascotas.objects.select_for_update(),
            pk=solicitud.mascota_id,
        )
        solicitud = get_object_or_404(
            SolicitudAdopcion.objects.select_for_update(),
            pk=solicitud_id,
        )
        if solicitud.estado != 'pendiente':
            messages.info(request, 'La solicitud ya fue procesada.')
        elif mascota.estado_adopcion != 'disponible' or mascota.adoptado_por_id:
            solicitud.estado = 'rechazada'
            solicitud.save(update_fields=('estado',))
            messages.error(request, 'La mascota ya no está disponible; la solicitud se marcó como rechazada.')
        else:
            mascota.adoptado_por = solicitud.cliente
            mascota.estado_adopcion = 'adoptado'
            mascota.save(update_fields=('adoptado_por', 'estado_adopcion'))
            solicitud.estado = 'aprobada'
            solicitud.save(update_fields=('estado',))
            SolicitudAdopcion.objects.filter(
                mascota=mascota,
                estado='pendiente',
            ).exclude(pk=solicitud.pk).update(
                estado='rechazada',
                pending_key=None,
            )
            messages.success(request, 'Solicitud aprobada y mascota asignada al cliente.')
    return redirect('gestion_inicio')
