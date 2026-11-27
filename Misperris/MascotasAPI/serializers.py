from rest_framework import serializers
from rest_framework.validators import UniqueValidator

from MascotasAPP.models import Clientes, Mascotas, SolicitudAdopcion


class OfflineIDMixin:
    def validate_offline_id(self, value):
        if self.instance and value != self.instance.offline_id:
            raise serializers.ValidationError(
                'El ID de sincronización no se puede modificar.'
            )
        return value


class MascotasSerializer(OfflineIDMixin, serializers.ModelSerializer):
    offline_id = serializers.UUIDField(
        required=True,
        validators=[UniqueValidator(queryset=Mascotas.objects.all())],
    )

    class Meta:
        model = Mascotas
        fields = (
            'id',
            'offline_id',
            'nombre',
            'raza',
            'sexo',
            'Edad',
            'descripcion',
            'añadido',
            'foto',
            'estado_adopcion',
            'adoptado_por',
        )

    def validate(self, attrs):
        adopted_by = attrs.get(
            'adoptado_por',
            self.instance.adoptado_por if self.instance else None,
        )
        state = attrs.get(
            'estado_adopcion',
            self.instance.estado_adopcion if self.instance else 'disponible',
        )
        if state == 'adoptado' and adopted_by is None:
            raise serializers.ValidationError({
                'adoptado_por': 'Selecciona el cliente que adoptó esta mascota.',
            })
        return attrs


class ClientesSerializer(OfflineIDMixin, serializers.ModelSerializer):
    offline_id = serializers.UUIDField(
        required=True,
        validators=[UniqueValidator(queryset=Clientes.objects.all())],
    )

    class Meta:
        model = Clientes
        fields = (
            'id',
            'offline_id',
            'usuario',
            'nombre',
            'apellido_paterno',
            'apellido_materno',
            'correo',
            'telefono',
            'direccion',
        )
        read_only_fields = ('usuario',)

    def validate_correo(self, value):
        clientes = Clientes.objects.filter(correo__iexact=value)
        if self.instance:
            clientes = clientes.exclude(pk=self.instance.pk)
        if clientes.exists():
            raise serializers.ValidationError(
                'Ya existe un cliente con este correo electrónico.'
            )
        return value


class SolicitudAdopcionSerializer(OfflineIDMixin, serializers.ModelSerializer):
    offline_id = serializers.UUIDField(
        required=True,
        validators=[UniqueValidator(queryset=SolicitudAdopcion.objects.all())],
    )

    class Meta:
        model = SolicitudAdopcion
        fields = ('id', 'offline_id', 'cliente', 'mascota', 'estado', 'solicitada')
        read_only_fields = ('estado', 'solicitada')

    def validate(self, attrs):
        cliente = attrs.get(
            'cliente',
            self.instance.cliente if self.instance else None,
        )
        mascota = attrs.get(
            'mascota',
            self.instance.mascota if self.instance else None,
        )
        if mascota is None:
            return attrs

        if mascota.estado_adopcion != 'disponible' or mascota.adoptado_por_id:
            raise serializers.ValidationError({
                'mascota': 'Esta mascota ya no está disponible.',
            })

        solicitudes = SolicitudAdopcion.objects.filter(
            cliente=cliente,
            mascota=mascota,
            estado='pendiente',
        )
        if self.instance:
            solicitudes = solicitudes.exclude(pk=self.instance.pk)
        if cliente is not None and solicitudes.exists():
            raise serializers.ValidationError(
                'Ya existe una solicitud pendiente para esta mascota.'
            )
        return attrs