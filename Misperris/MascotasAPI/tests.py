import json
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import OperationalError
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from rest_framework_simplejwt.authentication import JWTAuthentication

from MascotasAPP.permissions import SITE_ADMIN_GROUP_NAME
from MascotasAPP.models import Clientes, Mascotas, OfflineSubmission


class MascotasAPITests(APITestCase):
    def setUp(self):
        self.username = 'api_test_user'
        self.password = 'Test-password-123'
        get_user_model().objects.create_user(
            username=self.username,
            password=self.password,
        )
        self.admin = get_user_model().objects.get(username=self.username)
        admin_group, _ = Group.objects.get_or_create(name=SITE_ADMIN_GROUP_NAME)
        self.admin.groups.add(admin_group)

    def authenticate(self):
        response = self.client.post(
            reverse('token_obtain_pair'),
            {'username': self.username, 'password': self.password},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.client.credentials(
            HTTP_AUTHORIZATION='Bearer ' + response.data['access']
        )

    def mascota_payload(self, nombre='Luna'):
        return {
            'offline_id': str(uuid.uuid4()),
            'nombre': nombre,
            'raza': 'Mestiza',
            'sexo': 'H',
            'Edad': 2,
            'descripcion': 'Mascota de prueba',
            'estado_adopcion': 'disponible',
            'adoptado_por': None,
        }

    def cliente_payload(self, nombre='Ana', correo='ana@example.com'):
        return {
            'offline_id': str(uuid.uuid4()),
            'nombre': nombre,
            'apellido_paterno': 'Pérez',
            'apellido_materno': '',
            'correo': correo,
            'telefono': '+56912345678',
            'direccion': 'Calle de prueba 123',
        }

    def test_api_requires_jwt_and_token_enables_crud(self):
        list_url = reverse('mascotas-list')
        response = self.client.get(list_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.authenticate()
        mascota_payload = self.mascota_payload()
        response = self.client.post(
            list_url,
            mascota_payload,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        mascota_id = response.data['id']

        detail_url = reverse('mascotas-detail', args=[mascota_id])
        self.assertEqual(
            self.client.get(detail_url).status_code,
            status.HTTP_200_OK,
        )
        updated_payload = self.mascota_payload(nombre='Luna actualizada')
        updated_payload['offline_id'] = mascota_payload['offline_id']
        response = self.client.put(detail_url, updated_payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['nombre'], 'Luna actualizada')
        self.assertEqual(
            self.client.delete(detail_url).status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_api_root_requires_authentication_and_returns_default_message(self):
        response = self.client.get(reverse('api-root'))

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            response.data['detail'],
            'Authentication credentials were not provided.',
        )

    def test_api_root_with_jwt_lists_only_resources_and_never_exposes_token(self):
        self.authenticate()
        response = self.client.get(reverse('api-root'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(response.data),
            {'mascotas', 'clientes', 'solicitudes-adopcion'},
        )
        self.assertNotIn('access_token', response.data)
        self.assertNotIn('api_access_token', self.client.session)

    def test_site_admin_web_session_sees_resource_links_without_token(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse('api-root'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(response.data),
            {'mascotas', 'clientes', 'solicitudes-adopcion'},
        )
        self.assertNotIn('access_token', response.data)
        self.assertNotIn('api_access_token', self.client.session)

    def test_django_staff_web_session_sees_resource_links_without_token(self):
        staff_user = get_user_model().objects.create_user(
            username='django_staff',
            password='Staff-password-123',
            is_staff=True,
        )
        self.client.force_login(staff_user)

        self.assertNotIn('api_access_token', self.client.session)
        response = self.client.get(reverse('api-root'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(response.data),
            {'mascotas', 'clientes', 'solicitudes-adopcion'},
        )
        self.assertNotIn('access_token', response.data)

    def test_regular_client_cannot_obtain_token_or_access_api(self):
        customer = get_user_model().objects.create_user(
            username='regular_customer',
            password='Customer-password-123',
        )

        response = self.client.post(
            reverse('token_obtain_pair'),
            {'username': customer.username, 'password': 'Customer-password-123'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.force_login(customer)
        response = self.client.get(reverse('mascotas-list'))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        response = self.client.get(reverse('api-root'))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_clientes_endpoint_supports_crud(self):
        self.authenticate()
        list_url = reverse('clientes-list')

        response = self.client.post(
            list_url,
            self.cliente_payload(),
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        cliente_id = response.data['id']

        detail_url = reverse('clientes-detail', args=[cliente_id])
        self.assertEqual(
            self.client.get(detail_url).status_code,
            status.HTTP_200_OK,
        )
        updated_payload = self.cliente_payload(
            nombre='Ana actualizada',
            correo='ana.actualizada@example.com',
        )
        updated_payload['offline_id'] = response.data['offline_id']
        response = self.client.put(detail_url, updated_payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['nombre'], 'Ana actualizada')
        self.assertEqual(
            self.client.delete(detail_url).status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_solicitudes_endpoint_supports_crud(self):
        self.authenticate()
        cliente = Clientes.objects.create(**self.cliente_payload())
        mascota = Mascotas.objects.create(**self.mascota_payload())
        list_url = reverse('solicitudes-adopcion-list')
        request_payload = {
            'offline_id': str(uuid.uuid4()),
            'cliente': cliente.pk,
            'mascota': mascota.pk,
        }

        response = self.client.post(
            list_url,
            request_payload,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        solicitud_id = response.data['id']

        detail_url = reverse('solicitudes-adopcion-detail', args=[solicitud_id])
        self.assertEqual(
            self.client.get(detail_url).status_code,
            status.HTTP_200_OK,
        )
        response = self.client.put(
            detail_url,
            request_payload,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.delete(detail_url).status_code,
            status.HTTP_204_NO_CONTENT,
        )

    def test_sync_upload_creates_all_records(self):
        self.authenticate()
        records = [
            self.mascota_payload('Luna'),
            self.mascota_payload('Luna'),
        ]
        uploaded_file = SimpleUploadedFile(
            'mascotas.json',
            json.dumps(records).encode('utf-8'),
            content_type='application/json',
        )

        response = self.client.post(
            reverse('api_sync'),
            {'entidad': 'mascotas', 'archivo': uploaded_file},
            format='multipart',
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['insertados'], 2)
        self.assertEqual(Mascotas.objects.count(), 2)

        response = self.client.post(
            reverse('api_sync'),
            {'entidad': 'mascotas', 'registros': [records[0]]},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Mascotas.objects.count(), 2)

    def test_crud_create_is_queued_and_imported_after_database_recovery(self):
        self.authenticate()
        payload = self.mascota_payload('Pita')

        with tempfile.TemporaryDirectory() as queue_dir:
            with override_settings(OFFLINE_QUEUE_DIR=queue_dir):
                with patch.object(
                    JWTAuthentication,
                    'get_user',
                    side_effect=OperationalError('database unavailable'),
                ):
                    response = self.client.post(
                        reverse('mascotas-list'),
                        payload,
                        format='json',
                    )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_503_SERVICE_UNAVAILABLE,
                )
                self.assertTrue(response.json()['encolado'])
                self.assertNotIn('database', response.json()['detail'].lower())
                self.assertNotIn('mysql', response.json()['detail'].lower())
                queued_files = list(Path(queue_dir).glob('*.json'))
                self.assertEqual(len(queued_files), 1)
                local_record = json.loads(
                    queued_files[0].read_text(encoding='utf-8')
                )
                self.assertEqual(local_record['payload']['type'], 'api_sync')
                self.assertEqual(local_record['payload']['entidad'], 'mascotas')
                self.assertEqual(
                    local_record['payload']['registros'],
                    [payload],
                )

                self.client.force_login(self.admin)
                self.client.get(reverse('gestion_envios_pendientes'))
                submission = OfflineSubmission.objects.get(estado='pendiente')
                self.client.post(reverse(
                    'gestionar_envio_pendiente',
                    args=(submission.pk, 'guardar'),
                ))

                self.assertEqual(Mascotas.objects.count(), 1)
                self.assertEqual(Mascotas.objects.get().nombre, 'Pita')

    def test_invalid_offline_id_is_not_queued_and_reports_why(self):
        self.authenticate()
        payload = self.mascota_payload('Pita')
        payload['offline_id'] = 'no-es-un-uuid'

        with tempfile.TemporaryDirectory() as queue_dir:
            with override_settings(OFFLINE_QUEUE_DIR=queue_dir):
                with patch.object(
                    JWTAuthentication,
                    'get_user',
                    side_effect=OperationalError('database unavailable'),
                ):
                    response = self.client.post(
                        reverse('mascotas-list'),
                        payload,
                        format='json',
                    )

                self.assertEqual(
                    response.status_code,
                    status.HTTP_503_SERVICE_UNAVAILABLE,
                )
                self.assertFalse(response.json()['encolado'])
                self.assertIn('UUID válido', response.json()['detail'])
                self.assertEqual(list(Path(queue_dir).glob('*.json')), [])

    def test_sync_rejects_duplicate_client_emails_in_a_batch(self):
        self.authenticate()
        records = [
            self.cliente_payload(correo='ana@example.com'),
            self.cliente_payload(
                nombre='Otra Ana',
                correo='ANA@EXAMPLE.COM',
            ),
        ]

        response = self.client.post(
            reverse('api_sync'),
            {'entidad': 'clientes', 'registros': records},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Clientes.objects.count(), 0)

    def test_sync_rejects_duplicate_pending_requests_in_a_batch(self):
        self.authenticate()
        client = Clientes.objects.create(**self.cliente_payload())
        pet = Mascotas.objects.create(**self.mascota_payload())
        records = [
            {
                'offline_id': str(uuid.uuid4()),
                'cliente': client.pk,
                'mascota': pet.pk,
            },
            {
                'offline_id': str(uuid.uuid4()),
                'cliente': client.pk,
                'mascota': pet.pk,
            },
        ]

        response = self.client.post(
            reverse('api_sync'),
            {'entidad': 'solicitudes_adopcion', 'registros': records},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(client.solicitudes_adopcion.count(), 0)

    def test_sync_upload_is_queued_and_imported_after_database_recovery(self):
        self.authenticate()
        records = [self.mascota_payload('Cola offline')]

        with tempfile.TemporaryDirectory() as queue_dir:
            with override_settings(OFFLINE_QUEUE_DIR=queue_dir):
                uploaded_file = SimpleUploadedFile(
                    'mascotas.json',
                    json.dumps(records).encode('utf-8'),
                    content_type='application/json',
                )
                with patch.object(
                    JWTAuthentication,
                    'get_user',
                    side_effect=OperationalError('database unavailable'),
                ):
                    response = self.client.post(
                        reverse('api_sync'),
                        {'entidad': 'mascotas', 'archivo': uploaded_file},
                        format='multipart',
                    )
                    repeated_file = SimpleUploadedFile(
                        'mascotas.json',
                        json.dumps(records).encode('utf-8'),
                        content_type='application/json',
                    )
                    repeated_response = self.client.post(
                        reverse('api_sync'),
                        {'entidad': 'mascotas', 'archivo': repeated_file},
                        format='multipart',
                    )

                self.assertEqual(response.status_code, status.HTTP_503_SERVICE_UNAVAILABLE)
                self.assertTrue(response.json()['encolado'])
                self.assertTrue(repeated_response.json()['encolado'])
                self.assertEqual(Mascotas.objects.count(), 0)
                queued_files = list(Path(queue_dir).glob('*.json'))
                self.assertEqual(len(queued_files), 1)
                queue_file = queued_files[0]
                local_record = json.loads(queue_file.read_text(encoding='utf-8'))
                self.assertEqual(
                    local_record['payload']['registros'][0]['nombre'],
                    'Cola offline',
                )
                self.assertNotIn('authorization', local_record)

                self.client.force_login(self.admin)
                page = self.client.get(reverse('gestion_envios_pendientes'))
                self.assertContains(page, 'Cola offline')
                submission = OfflineSubmission.objects.get(estado='pendiente')
                self.assertEqual(submission.payload['type'], 'api_sync')

                review_response = self.client.post(reverse(
                    'gestionar_envio_pendiente',
                    args=(submission.pk, 'guardar'),
                ))

                self.assertRedirects(
                    review_response,
                    reverse('gestion_envios_pendientes'),
                )
                self.assertEqual(Mascotas.objects.count(), 1)
                submission.refresh_from_db()
                self.assertEqual(submission.estado, 'guardada')

    def test_sync_validation_error_does_not_save_partial_batch(self):
        self.authenticate()
        records = [
            self.mascota_payload(),
            {
                'offline_id': str(uuid.uuid4()),
                'nombre': 'Registro inválido',
                'sexo': 'H',
                'Edad': 2,
                'estado_adopcion': 'disponible',
            },
        ]

        response = self.client.post(
            reverse('api_sync'),
            {'entidad': 'mascotas', 'registros': records},
            format='json',
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Mascotas.objects.count(), 0)
