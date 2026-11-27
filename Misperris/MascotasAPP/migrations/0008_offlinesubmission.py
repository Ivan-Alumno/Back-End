import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('MascotasAPP', '0007_clientes_usuario_solicitudadopcion'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='OfflineSubmission',
            fields=[
                ('id', models.UUIDField(editable=False, primary_key=True, serialize=False)),
                ('received_at', models.DateTimeField(verbose_name='Recibida')),
                ('method', models.CharField(max_length=10, verbose_name='Método')),
                ('path', models.CharField(max_length=500, verbose_name='Ruta')),
                ('payload', models.JSONField(default=dict, verbose_name='Datos recibidos')),
                ('estado', models.CharField(
                    choices=[
                        ('pendiente', 'Pendiente de revisión'),
                        ('guardada', 'Guardada'),
                        ('descartada', 'Descartada'),
                    ],
                    default='pendiente',
                    max_length=12,
                    verbose_name='Estado',
                )),
                ('reviewed_at', models.DateTimeField(
                    blank=True,
                    null=True,
                    verbose_name='Revisada',
                )),
                ('reviewed_by', models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='envios_fuera_de_linea_revisados',
                    to=settings.AUTH_USER_MODEL,
                    verbose_name='Revisada por',
                )),
            ],
            options={
                'verbose_name': 'Envío pendiente por conexión',
                'verbose_name_plural': 'Envíos pendientes por conexión',
                'db_table': 'db_envios_fuera_de_linea',
                'ordering': ('-received_at',),
            },
        ),
    ]
