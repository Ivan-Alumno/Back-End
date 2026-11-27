import uuid

from django.db import migrations, models

import MascotasAPP.validators


def validate_existing_unique_values(apps, schema_editor):
    database = schema_editor.connection.alias
    Clientes = apps.get_model('MascotasAPP', 'Clientes')
    solicitudes = apps.get_model('MascotasAPP', 'SolicitudAdopcion')

    seen_emails = set()
    for email in Clientes.objects.using(database).values_list(
        'correo',
        flat=True,
    ).iterator():
        normalized_email = email.casefold()
        if normalized_email in seen_emails:
            raise RuntimeError(
                'Hay correos de cliente duplicados (ignorando mayúsculas) en '
                'la base actual. Corrígelos antes de aplicar esta migración.'
            )
        seen_emails.add(normalized_email)

    pending_pairs = set()
    pending_requests = solicitudes.objects.using(database).filter(
        estado='pendiente',
    ).values_list('cliente_id', 'mascota_id')
    for pair in pending_requests.iterator():
        if pair in pending_pairs:
            raise RuntimeError(
                'Hay solicitudes pendientes duplicadas para el mismo cliente '
                'y mascota. Resuélvelas antes de aplicar esta migración.'
            )
        pending_pairs.add(pair)


def populate_offline_ids(apps, schema_editor):
    database = schema_editor.connection.alias
    for model_name in ('Mascotas', 'Clientes', 'SolicitudAdopcion'):
        model = apps.get_model('MascotasAPP', model_name)
        records = model.objects.using(database).filter(offline_id__isnull=True)
        for record in records.iterator():
            record.offline_id = uuid.uuid4()
            record.save(using=database, update_fields=('offline_id',))

    solicitudes = apps.get_model('MascotasAPP', 'SolicitudAdopcion')
    pending = solicitudes.objects.using(database).filter(estado='pendiente')
    for solicitud in pending.iterator():
        solicitud.pending_key = f'{solicitud.cliente_id}:{solicitud.mascota_id}'
        solicitud.save(using=database, update_fields=('pending_key',))


class Migration(migrations.Migration):

    dependencies = [
        ('MascotasAPP', '0008_offlinesubmission'),
    ]

    operations = [
        migrations.RunPython(
            validate_existing_unique_values,
            migrations.RunPython.noop,
        ),
        migrations.AddField(
            model_name='mascotas',
            name='offline_id',
            field=models.UUIDField(
                editable=False,
                null=True,
                verbose_name='ID de sincronización',
            ),
        ),
        migrations.AddField(
            model_name='clientes',
            name='offline_id',
            field=models.UUIDField(
                editable=False,
                null=True,
                verbose_name='ID de sincronización',
            ),
        ),
        migrations.AddField(
            model_name='solicitudadopcion',
            name='offline_id',
            field=models.UUIDField(
                editable=False,
                null=True,
                verbose_name='ID de sincronización',
            ),
        ),
        migrations.AddField(
            model_name='solicitudadopcion',
            name='pending_key',
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=64,
                null=True,
            ),
        ),
        migrations.RunPython(
            populate_offline_ids,
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name='mascotas',
            name='offline_id',
            field=models.UUIDField(
                default=uuid.uuid4,
                editable=False,
                unique=True,
                verbose_name='ID de sincronización',
            ),
        ),
        migrations.AlterField(
            model_name='clientes',
            name='offline_id',
            field=models.UUIDField(
                default=uuid.uuid4,
                editable=False,
                unique=True,
                verbose_name='ID de sincronización',
            ),
        ),
        migrations.AlterField(
            model_name='solicitudadopcion',
            name='offline_id',
            field=models.UUIDField(
                default=uuid.uuid4,
                editable=False,
                unique=True,
                verbose_name='ID de sincronización',
            ),
        ),
        migrations.AlterField(
            model_name='solicitudadopcion',
            name='pending_key',
            field=models.CharField(
                blank=True,
                editable=False,
                max_length=64,
                null=True,
                unique=True,
            ),
        ),
        migrations.AlterField(
            model_name='clientes',
            name='correo',
            field=models.EmailField(
                max_length=254,
                unique=True,
                validators=[MascotasAPP.validators.validate_email_domain_suffix],
                verbose_name='Correo electrónico',
            ),
        ),
    ]
