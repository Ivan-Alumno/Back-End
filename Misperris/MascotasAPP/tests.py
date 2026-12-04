import base64
import json
import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, identify_hasher, make_password
from django.contrib.auth.models import Group
from django.db import OperationalError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse

from MascotasAPP.offline_queue import store_offline_submission
from MascotasAPP.models import Clientes, Mascotas, OfflineSubmission, SolicitudAdopcion
from MascotasAPP.permissions import SITE_ADMIN_GROUP_NAME


def isolate_adoptables_snapshot(test_case):
    snapshot_dir = tempfile.TemporaryDirectory()
    test_case.addCleanup(snapshot_dir.cleanup)
    test_case.snapshot_path = Path(snapshot_dir.name) / 'adoptables.json'
    snapshot_settings = override_settings(
        OFFLINE_ADOPTABLES_SNAPSHOT_PATH=test_case.snapshot_path,
    )
    snapshot_settings.enable()
    test_case.addCleanup(snapshot_settings.disable)


class PublicAdoptionFlowTests(TestCase):
    def setUp(self):
        isolate_adoptables_snapshot(self)
        self.pet = Mascotas.objects.create(
            nombre='Luna',
            raza='Mestiza',
            sexo='H',
            Edad='1.0',
            descripcion='Amigable',
        )

    def test_public_pages_and_authentication_forms_render(self):
        for route_name in ('inicio', 'adoptables', 'login', 'registro'):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)

        homepage = self.client.get(reverse('inicio'))
        self.assertContains(homepage, 'href="/api/"')
        self.assertContains(homepage, '>API</a>')

        gallery = self.client.get(reverse('adoptables'))
        self.assertContains(gallery, 'Inicia sesión para adoptar')
        self.assertNotContains(gallery, 'Crear cuenta')
        self.assertNotContains(gallery, 'Quienes Somos')
        self.assertContains(self.client.get(reverse('login')), 'href="/api/"')

    def test_login_error_is_rendered_below_password_field(self):
        response = self.client.post(reverse('login'), {
            'username': 'adoptante',
            'password': 'incorrecta',
        })

        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        password_field_position = content.index('name="password"')
        error_position = content.index('class="form-errors"')
        self.assertGreater(error_position, password_field_position)

    def test_password_rules_are_explained_without_default_help_list(self):
        response = self.client.get(reverse('registro'))

        self.assertContains(response, 'data-password-rule="length"')
        self.assertContains(response, 'data-password-rule="numeric"')
        self.assertContains(response, 'data-password-rule="match"')
        self.assertContains(response, 'password-validation.js')
        self.assertContains(response, 'contraseñas comunes')

    def test_password_confirmation_starts_neutral_instead_of_claiming_match(self):
        response = self.client.get(reverse('registro'))

        self.assertContains(response, 'Confirma tu contraseña')
        self.assertContains(response, 'data-message-mismatch="Las contraseñas no coinciden"')
        self.assertContains(response, 'data-message-match="Las contraseñas coinciden"')
        self.assertNotContains(response, '>Las contraseñas coinciden</li>')

    def test_pet_age_is_formatted_as_years_and_months(self):
        cases = (
            ('0.3', '4 meses'),
            ('0.5', '6 meses'),
            ('1.0', '1 año'),
            ('1.5', '1 año y 6 meses'),
            ('2.0', '2 años'),
        )

        for age, expected in cases:
            with self.subTest(age=age):
                pet = Mascotas(
                    nombre='Luna',
                    raza='Mestiza',
                    sexo='H',
                    Edad=Decimal(age),
                    descripcion='Amigable',
                )
                self.assertEqual(pet.edad_formateada, expected)

    def test_homepage_shows_database_totals_and_banner(self):
        Clientes.objects.create(
            nombre='Ana',
            apellido_paterno='Pérez',
            correo='ana@example.com',
            telefono='56912345678',
            direccion='Calle de prueba 123',
        )

        response = self.client.get(reverse('inicio'))

        self.assertEqual(response.context['cantidad_clientes'], 1)
        self.assertEqual(response.context['cantidad_mascotas'], 1)
        self.assertContains(response, 'images/Perros_portada.png')
        self.assertContains(response, 'home-clock')
        self.assertContains(response, 'Edad:</strong> 1 año')
        self.assertNotContains(
            response,
            'La página no está completamente disponible por el momento',
        )

        gallery = self.client.get(reverse('adoptables'))
        self.assertContains(gallery, 'Edad:</strong> 1 año')

    def test_registration_creates_user_and_linked_client(self):
        response = self.client.post(reverse('registro'), {
            'username': 'adoptante',
            'correo': 'adoptante@example.com',
            'nombre': 'Ana',
            'apellido_paterno': 'Pérez',
            'apellido_materno': 'Lagos',
            'telefono': '56912345678',
            'direccion': 'Calle de prueba 123',
            'password1': 'UnaClaveSegura!482',
            'password2': 'UnaClaveSegura!482',
        })

        self.assertRedirects(response, reverse('adoptables'))
        user = get_user_model().objects.get(username='adoptante')
        self.assertTrue(user.check_password('UnaClaveSegura!482'))
        self.assertEqual(user.perfil_cliente.correo, 'adoptante@example.com')
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_existing_account_can_log_in(self):
        get_user_model().objects.create_user(
            username='adoptante',
            password='UnaClaveSegura!482',
        )

        response = self.client.post(reverse('login'), {
            'username': 'adoptante',
            'password': 'UnaClaveSegura!482',
        })

        self.assertRedirects(response, reverse('inicio'))
        self.assertTrue(response.wsgi_request.user.is_authenticated)
        login_page = self.client.get(reverse('login'))
        self.assertContains(login_page, 'Admin_perris')

    def test_registered_customer_can_submit_only_one_pending_request(self):
        user = get_user_model().objects.create_user(
            username='adoptante',
            password='UnaClaveSegura!482',
        )
        Clientes.objects.create(
            usuario=user,
            nombre='Ana',
            apellido_paterno='Pérez',
            correo='ana@example.com',
            telefono='56912345678',
            direccion='Calle de prueba 123',
        )
        self.client.force_login(user)
        url = reverse('solicitar_adopcion', args=(self.pet.pk,))

        first_response = self.client.post(url)
        second_response = self.client.post(url)

        self.assertRedirects(first_response, reverse('adoptables'))
        self.assertRedirects(second_response, reverse('adoptables'))
        self.assertEqual(SolicitudAdopcion.objects.count(), 1)
        self.assertEqual(self.pet.estado_adopcion, 'disponible')

    def test_anonymous_user_cannot_submit_adoption_request(self):
        response = self.client.post(
            reverse('solicitar_adopcion', args=(self.pet.pk,))
        )

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('solicitar_adopcion', args=(self.pet.pk,))}",
        )
        self.assertEqual(SolicitudAdopcion.objects.count(), 0)


class SiteAdministratorTests(TestCase):
    def setUp(self):
        self.pet = Mascotas.objects.create(
            nombre='Luna',
            raza='Mestiza',
            sexo='H',
            Edad='1.0',
            descripcion='Amigable',
        )
        self.user = get_user_model().objects.create_user(
            username='adoptante',
            password='UnaClaveSegura!482',
        )
        self.client_profile = Clientes.objects.create(
            usuario=self.user,
            nombre='Ana',
            apellido_paterno='Pérez',
            correo='ana@example.com',
            telefono='56912345678',
            direccion='Calle de prueba 123',
        )
        self.site_admin = get_user_model().objects.create_user(
            username='gestor',
            password='OtraClaveSegura!482',
        )
        group, _ = Group.objects.get_or_create(name=SITE_ADMIN_GROUP_NAME)
        self.site_admin.groups.add(group)
        self.request = SolicitudAdopcion.objects.create(
            cliente=self.client_profile,
            mascota=self.pet,
        )

    def test_regular_account_cannot_open_private_admin_area(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('gestion_inicio'), follow=True)

        self.assertRedirects(response, reverse('inicio'))
        self.assertContains(
            response,
            'No tienes permisos para acceder al área de administración.',
        )

    def test_regular_account_is_redirected_from_every_management_section(self):
        self.client.force_login(self.user)

        for route_name in ('gestion_clientes', 'gestion_mascotas'):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertRedirects(response, reverse('inicio'))

    def test_site_administrator_can_open_private_dashboard(self):
        self.client.force_login(self.site_admin)

        response = self.client.get(reverse('gestion_inicio'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Luna')

    def test_site_administrator_can_open_client_and_pet_management(self):
        self.client.force_login(self.site_admin)

        clients_response = self.client.get(reverse('gestion_clientes'))
        pets_response = self.client.get(reverse('gestion_mascotas'))

        self.assertEqual(clients_response.status_code, 200)
        self.assertEqual(pets_response.status_code, 200)
        self.assertContains(clients_response, 'ana@example.com')
        self.assertContains(pets_response, 'Luna')

    def test_site_administrator_can_create_client_and_pet_records(self):
        self.client.force_login(self.site_admin)

        client_response = self.client.post(
            reverse('gestion_cliente_nuevo'),
            {
                'nombre': 'Mario',
                'apellido_paterno': 'Díaz',
                'apellido_materno': '',
                'correo': 'mario@example.com',
                'telefono': '56922222222',
                'direccion': 'Dirección de prueba',
            },
        )
        pet_response = self.client.post(
            reverse('gestion_mascota_nueva'),
            {
                'nombre': 'Nube',
                'raza': 'Mestiza',
                'sexo': 'D',
                'Edad': '0.5',
                'descripcion': 'Tranquila',
                'estado_adopcion': 'disponible',
                'adoptado_por': '',
            },
        )

        self.assertRedirects(client_response, reverse('gestion_clientes'))
        self.assertRedirects(pet_response, reverse('gestion_mascotas'))
        self.assertTrue(Clientes.objects.filter(correo='mario@example.com').exists())
        self.assertTrue(Mascotas.objects.filter(nombre='Nube').exists())

    def test_approving_request_assigns_pet_and_rejects_competing_requests(self):
        other_client = Clientes.objects.create(
            nombre='Luis',
            apellido_paterno='Rojas',
            correo='luis@example.com',
            telefono='56911111111',
            direccion='Otra dirección de prueba',
        )
        competing_request = SolicitudAdopcion.objects.create(
            cliente=other_client,
            mascota=self.pet,
        )
        self.client.force_login(self.site_admin)

        response = self.client.post(reverse(
            'gestionar_solicitud',
            args=(self.request.pk, 'aprobar'),
        ))

        self.assertRedirects(response, reverse('gestion_inicio'))
        self.pet.refresh_from_db()
        self.request.refresh_from_db()
        competing_request.refresh_from_db()
        self.assertEqual(self.pet.adoptado_por, self.client_profile)
        self.assertEqual(self.pet.estado_adopcion, 'adoptado')
        self.assertEqual(self.request.estado, 'aprobada')
        self.assertEqual(competing_request.estado, 'rechazada')

    def test_rejecting_request_keeps_pet_available(self):
        self.client.force_login(self.site_admin)

        self.client.post(reverse(
            'gestionar_solicitud',
            args=(self.request.pk, 'rechazar'),
        ))

        self.pet.refresh_from_db()
        self.request.refresh_from_db()
        self.assertEqual(self.pet.estado_adopcion, 'disponible')
        self.assertEqual(self.request.estado, 'rechazada')

    def test_management_command_assigns_site_admin_role_without_setting_staff(self):
        account = get_user_model().objects.create_user(
            username='nuevo_gestor',
            password='UnaClaveSegura!482',
        )

        call_command(
            'crear_administrador_web',
            'nuevo_gestor',
            'gestor@example.com',
            stdout=StringIO(),
        )

        account.refresh_from_db()
        self.assertFalse(account.is_staff)
        self.assertTrue(account.groups.filter(name=SITE_ADMIN_GROUP_NAME).exists())
        self.assertTrue(
            account.has_perm('MascotasAPP.change_mascotas')
        )
        self.client.force_login(account)
        homepage = self.client.get(reverse('inicio'))
        self.assertContains(homepage, 'Administración')
        self.assertContains(homepage, 'Clientes')
        self.assertContains(homepage, 'Mascotas')

    @patch(
        'MascotasAPP.management.commands.crear_administrador_web.getpass',
        side_effect=('ClaveNuevaSegura!482', 'ClaveNuevaSegura!482'),
    )
    def test_management_command_creates_admin_with_interactive_password(self, getpass_mock):
        call_command(
            'crear_administrador_web',
            'nuevo_administrador',
            'admin@example.com',
            stdout=StringIO(),
        )

        account = get_user_model().objects.get(username='nuevo_administrador')
        self.assertTrue(account.check_password('ClaveNuevaSegura!482'))
        self.assertFalse(account.is_staff)
        self.assertTrue(account.groups.filter(name=SITE_ADMIN_GROUP_NAME).exists())
        self.assertEqual(getpass_mock.call_count, 2)


class OfflineSubmissionTests(TestCase):
    def setUp(self):
        isolate_adoptables_snapshot(self)
        self.pet = Mascotas.objects.create(
            nombre='Luna',
            raza='Mestiza',
            sexo='H',
            Edad='1.0',
            descripcion='Amigable',
        )
        self.user = get_user_model().objects.create_user(
            username='adoptante',
            password='UnaClaveSegura!482',
        )
        self.admin = get_user_model().objects.create_user(
            username='gestor',
            password='OtraClaveSegura!482',
        )
        group, _ = Group.objects.get_or_create(name=SITE_ADMIN_GROUP_NAME)
        self.admin.groups.add(group)
        Clientes.objects.create(
            usuario=self.user,
            nombre='Ana',
            apellido_paterno='Pérez',
            correo='ana@example.com',
            telefono='56912345678',
            direccion='Calle de prueba 123',
        )

    def test_homepage_keeps_its_layout_when_database_is_unavailable(self):
        with patch.object(
            Mascotas.objects,
            'order_by',
            side_effect=OperationalError('database unavailable'),
        ):
            response = self.client.get(reverse('inicio'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'home-banner')
        self.assertContains(response, 'home-stat-card')
        self.assertContains(response, 'href="/api/"')
        self.assertContains(response, 'El contenido no está disponible')
        self.assertContains(
            response,
            'La página no está completamente disponible por el momento',
        )
        self.assertNotContains(response, 'base de datos')
        self.assertNotContains(response, 'MySQL')
        self.assertNotContains(response, 'Estamos temporalmente sin conexión')

    def test_homepage_refreshes_adoptables_snapshot_while_database_is_available(self):
        response = self.client.get(reverse('inicio'))
        snapshot = json.loads(
            self.snapshot_path.read_text(encoding='utf-8')
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [pet['nombre'] for pet in snapshot['mascotas']],
            [self.pet.nombre],
        )

    def test_authentication_forms_remain_available_when_database_is_unavailable(self):
        with patch(
            'MascotasAPP.middleware.try_sync_offline_submissions',
            side_effect=OperationalError('database unavailable'),
        ):
            login_page = self.client.get(reverse('login'))
            registration_page = self.client.get(reverse('registro'))

        self.assertEqual(login_page.status_code, 200)
        self.assertContains(login_page, 'name="username"')
        self.assertContains(login_page, 'name="password"')
        self.assertEqual(registration_page.status_code, 200)
        self.assertContains(registration_page, 'name="password1"')
        self.assertContains(registration_page, 'name="password2"')
        self.assertIn('csrftoken', login_page.cookies)
        self.assertIn('csrftoken', registration_page.cookies)

    def test_database_connection_error_saves_safe_post_and_returns_503(self):
        self.client.force_login(self.user)
        url = reverse('solicitar_adopcion', args=(self.pet.pk,))
        client = Clientes.objects.get(usuario=self.user)

        with tempfile.TemporaryDirectory() as queue_dir:
            with override_settings(OFFLINE_QUEUE_DIR=queue_dir):
                with patch.object(
                    Mascotas.objects,
                    'select_for_update',
                    side_effect=OperationalError('database unavailable'),
                ):
                    response = self.client.post(url, {
                        'nota': 'Solicitud de prueba',
                        'password': 'no-guardar-esta-clave',
                        'cliente_offline_id': str(client.offline_id),
                        'mascota_offline_id': str(self.pet.offline_id),
                    })

                self.assertEqual(response.status_code, 503)
                self.assertContains(
                    response,
                    'Ocurrió un problema al procesar tu solicitud',
                    status_code=503,
                )
                self.assertContains(
                    response,
                    'lista de espera',
                    status_code=503,
                )
                self.assertNotContains(response, 'base de datos', status_code=503)
                self.assertNotContains(response, 'MySQL', status_code=503)
                self.assertContains(
                    response,
                    '<meta http-equiv="refresh" content="3;url=/">',
                    status_code=503,
                )
                queued_files = list(Path(queue_dir).glob('*.json'))
                self.assertEqual(len(queued_files), 1)
                record = json.loads(queued_files[0].read_text(encoding='utf-8'))
                self.assertEqual(
                    record['payload']['type'],
                    'web_adoption_request',
                )
                self.assertEqual(
                    record['payload']['cliente_offline_id'],
                    str(client.offline_id),
                )
                self.assertEqual(
                    record['payload']['mascota_offline_id'],
                    str(self.pet.offline_id),
                )
                self.assertNotIn('no-guardar-esta-clave', Path(queue_dir).joinpath(
                    queued_files[0].name
                ).read_text(encoding='utf-8'))

    def test_login_database_error_queues_username_without_password(self):
        with tempfile.TemporaryDirectory() as queue_dir:
            with override_settings(OFFLINE_QUEUE_DIR=queue_dir):
                with patch(
                    'django.contrib.auth.backends.ModelBackend.authenticate',
                    side_effect=OperationalError('database unavailable'),
                ):
                    response = self.client.post(
                        reverse('login'),
                        {
                            'username': 'adoptante',
                            'password': 'no-guardar-esta-clave',
                        },
                    )

                self.assertEqual(response.status_code, 503)
                self.assertContains(
                    response,
                    'No se pudo iniciar sesión ahora',
                    status_code=503,
                )
                self.assertContains(
                    response,
                    '<meta http-equiv="refresh" content="3;url=/">',
                    status_code=503,
                )
                queued_files = list(Path(queue_dir).glob('*.json'))
                self.assertEqual(len(queued_files), 1)
                queued_record = json.loads(
                    queued_files[0].read_text(encoding='utf-8')
                )
                self.assertEqual(
                    queued_record['payload'],
                    {
                        'type': 'web_login_attempt',
                        'fields': {'username': 'adoptante'},
                    },
                )

    def test_registration_is_queued_as_json_with_a_password_hash(self):
        request = RequestFactory().post(
            '/cuenta/registro/',
            {
                'username': 'offline_user',
                'password1': 'UnaClaveSegura!482',
                'password2': 'UnaClaveSegura!482',
                'correo': 'offline@example.com',
                'nombre': 'Offline',
                'apellido_paterno': 'Usuario',
                'apellido_materno': '',
                'telefono': '56912345678',
                'direccion': 'Calle offline 123',
            },
        )

        with tempfile.TemporaryDirectory() as queue_dir:
            with override_settings(OFFLINE_QUEUE_DIR=queue_dir):
                store_offline_submission(request)
                queued_file = next(Path(queue_dir).glob('*.json'))
                queued_record = json.loads(
                    queued_file.read_text(encoding='utf-8')
                )

        payload = queued_record['payload']
        self.assertEqual(payload['type'], 'web_registration')
        self.assertNotIn('password1', payload)
        identify_hasher(payload['password_hash'])
        self.assertTrue(check_password(
            'UnaClaveSegura!482',
            payload['password_hash'],
        ))

    def test_web_form_queue_json_keeps_uploaded_file_contents(self):
        image_bytes = b'fake image bytes for offline queue'
        request = RequestFactory().post(
            '/gestion/mascotas/nueva/',
            {
                'nombre': 'Foto pendiente',
                'foto': SimpleUploadedFile(
                    'mascota.jpg',
                    image_bytes,
                    content_type='image/jpeg',
                ),
            },
        )

        with tempfile.TemporaryDirectory() as queue_dir:
            with override_settings(OFFLINE_QUEUE_DIR=queue_dir):
                store_offline_submission(request)
                queued_file = next(Path(queue_dir).glob('*.json'))
                queued_record = json.loads(
                    queued_file.read_text(encoding='utf-8')
                )

        upload = queued_record['payload']['uploads'][0]
        self.assertEqual(upload['filename'], 'mascota.jpg')
        self.assertEqual(
            base64.b64decode(upload['content_base64']),
            image_bytes,
        )

    def test_adoptables_keep_the_gallery_layout_when_database_is_down(self):
        with patch.object(
            Mascotas.objects,
            'all',
            side_effect=OperationalError('database unavailable'),
        ):
            response = self.client.get(reverse('adoptables'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'site-header')
        self.assertContains(response, 'pet-grid')
        self.assertContains(
            response,
            '/media/Mascotas/Dificultades_tecnicas.jpg',
        )
        self.assertContains(response, 'Información temporalmente no disponible')

    def test_adoptables_snapshot_is_saved_and_shown_when_database_is_down(self):
        extra_pets = [
            Mascotas.objects.create(
                nombre=f'Mascota {index}',
                raza='Mestiza',
                sexo='H',
                Edad='1.0',
                descripcion=f'Descripción {index}',
            )
            for index in (2, 3)
        ]
        expected_names = {self.pet.nombre} | {
            pet.nombre for pet in extra_pets
        }

        with tempfile.TemporaryDirectory() as snapshot_dir:
            snapshot_path = Path(snapshot_dir) / 'adoptables.json'
            with override_settings(
                OFFLINE_ADOPTABLES_SNAPSHOT_PATH=snapshot_path,
            ):
                online_response = self.client.get(reverse('adoptables'))
                snapshot = json.loads(
                    snapshot_path.read_text(encoding='utf-8')
                )
                self.assertEqual(online_response.status_code, 200)
                self.assertEqual(len(snapshot['mascotas']), 3)
                self.assertEqual(
                    {pet['nombre'] for pet in snapshot['mascotas']},
                    expected_names,
                )

                with patch.object(
                    Mascotas.objects,
                    'all',
                    side_effect=OperationalError('database unavailable'),
                ):
                    offline_response = self.client.get(reverse('adoptables'))

        self.assertEqual(offline_response.status_code, 200)
        for name in expected_names:
            self.assertContains(offline_response, name)
        self.assertContains(
            offline_response,
            'Mostrando las últimas mascotas',
        )

    def test_admin_can_import_queued_registration(self):
        submission = OfflineSubmission.objects.create(
            id='4d189e23-3d3b-4e27-a61c-d676df189526',
            received_at='2026-11-26T10:00:00+00:00',
            method='POST',
            path='/cuenta/registro/',
            payload={
                'type': 'web_registration',
                'fields': {
                    'username': 'queued_user',
                    'correo': 'queued@example.com',
                    'nombre': 'Usuario',
                    'apellido_paterno': 'En cola',
                    'apellido_materno': '',
                    'telefono': '56912345678',
                    'direccion': 'Calle de prueba 123',
                },
                'password_hash': make_password('UnaClaveSegura!482'),
            },
        )
        self.client.force_login(self.admin)

        response = self.client.post(reverse(
            'gestionar_envio_pendiente',
            args=(submission.pk, 'guardar'),
        ))

        self.assertRedirects(response, reverse('gestion_envios_pendientes'))
        created_user = get_user_model().objects.get(username='queued_user')
        self.assertTrue(created_user.check_password('UnaClaveSegura!482'))
        self.assertTrue(Clientes.objects.filter(usuario=created_user).exists())
        submission.refresh_from_db()
        self.assertEqual(submission.estado, 'guardada')

    def test_admin_can_import_queued_adoption_request(self):
        client = Clientes.objects.get(usuario=self.user)
        submission = OfflineSubmission.objects.create(
            id='4d189e23-3d3b-4e27-a61c-d676df189527',
            received_at='2026-11-26T10:00:00+00:00',
            method='POST',
            path=f'/adopcion/solicitar/{self.pet.pk}/',
            payload={
                'type': 'web_adoption_request',
                'cliente_offline_id': str(client.offline_id),
                'mascota_offline_id': str(self.pet.offline_id),
            },
        )
        self.client.force_login(self.admin)

        response = self.client.post(reverse(
            'gestionar_envio_pendiente',
            args=(submission.pk, 'guardar'),
        ))

        self.assertRedirects(response, reverse('gestion_envios_pendientes'))
        self.assertTrue(SolicitudAdopcion.objects.filter(
            cliente=client,
            mascota=self.pet,
            estado='pendiente',
        ).exists())
        submission.refresh_from_db()
        self.assertEqual(submission.estado, 'guardada')

    def test_admin_can_import_queued_mascota_form(self):
        submission = OfflineSubmission.objects.create(
            id='4d189e23-3d3b-4e27-a61c-d676df189528',
            received_at='2026-11-26T10:00:00+00:00',
            method='POST',
            path='/gestion/mascotas/nueva/',
            payload={
                'type': 'web_admin_form',
                'entidad': 'mascotas',
                'accion': 'crear',
                'registro_id': None,
                'fields': {
                    'nombre': 'Cola',
                    'raza': 'Mestiza',
                    'sexo': 'D',
                    'Edad': '0.5',
                    'descripcion': 'Mascota agregada sin conexión',
                    'estado_adopcion': 'disponible',
                    'adoptado_por': '',
                },
                'uploads': [],
            },
        )
        self.client.force_login(self.admin)

        response = self.client.post(reverse(
            'gestionar_envio_pendiente',
            args=(submission.pk, 'guardar'),
        ))

        self.assertRedirects(response, reverse('gestion_envios_pendientes'))
        self.assertTrue(Mascotas.objects.filter(nombre='Cola').exists())
        submission.refresh_from_db()
        self.assertEqual(submission.estado, 'guardada')

    def test_local_queue_is_transferred_to_database_when_connection_returns(self):
        with tempfile.TemporaryDirectory() as queue_dir:
            with override_settings(OFFLINE_QUEUE_DIR=queue_dir):
                local_file = Path(queue_dir) / '4d189e23-3d3b-4e27-a61c-d676df189523.json'
                local_file.write_text(json.dumps({
                    'id': '4d189e23-3d3b-4e27-a61c-d676df189523',
                    'received_at': '2026-11-26T10:00:00+00:00',
                    'method': 'POST',
                    'path': '/adopcion/solicitar/1/',
                    'payload': {'fields': {}, 'uploads': []},
                }), encoding='utf-8')

                self.client.get(reverse('inicio'))

                self.assertFalse(local_file.exists())
                self.assertTrue(OfflineSubmission.objects.filter(
                    pk='4d189e23-3d3b-4e27-a61c-d676df189523',
                    estado='pendiente',
                ).exists())

    def test_site_admin_can_keep_or_discard_a_queued_record(self):
        to_keep = OfflineSubmission.objects.create(
            id='4d189e23-3d3b-4e27-a61c-d676df189524',
            received_at='2026-11-26T10:00:00+00:00',
            method='POST',
            path='/adopcion/solicitar/1/',
            payload={'fields': {'nota': ['Conservar']}, 'uploads': []},
        )
        to_discard = OfflineSubmission.objects.create(
            id='4d189e23-3d3b-4e27-a61c-d676df189525',
            received_at='2026-11-26T10:00:00+00:00',
            method='POST',
            path='/adopcion/solicitar/1/',
            payload={'fields': {'nota': ['Descartar']}, 'uploads': []},
        )
        self.client.force_login(self.admin)

        page = self.client.get(reverse('gestion_envios_pendientes'))
        keep_response = self.client.post(reverse(
            'gestionar_envio_pendiente',
            args=(to_keep.pk, 'guardar'),
        ))
        discard_response = self.client.post(reverse(
            'gestionar_envio_pendiente',
            args=(to_discard.pk, 'descartar'),
        ))

        self.assertEqual(page.status_code, 200)
        self.assertContains(page, 'Conservar')
        self.assertRedirects(keep_response, reverse('gestion_envios_pendientes'))
        self.assertRedirects(discard_response, reverse('gestion_envios_pendientes'))
        to_keep.refresh_from_db()
        to_discard.refresh_from_db()
        self.assertEqual(to_keep.estado, 'guardada')
        self.assertEqual(to_keep.payload['fields']['nota'], ['Conservar'])
        self.assertEqual(to_discard.estado, 'descartada')
        self.assertEqual(to_discard.payload, {})
