from django.urls import include, path
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from MascotasAPI.views import (
    ClientesViewSet,
    MascotasViewSet,
    SolicitudAdopcionViewSet,
    sincronizar_registros,
)
from MascotasAPI.permissions import (
    IsAPIAdminOrWebAdmin,
    user_can_manage_api,
)


class AdminTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        if not user_can_manage_api(self.user):
            raise AuthenticationFailed('Solo los administradores pueden usar la API.')
        return data


class AdminTokenObtainPairView(TokenObtainPairView):
    serializer_class = AdminTokenObtainPairSerializer


class AuthenticatedAPIRootView(DefaultRouter.APIRootView):
    permission_classes = (IsAPIAdminOrWebAdmin,)


class AuthenticatedAPIRouter(DefaultRouter):
    APIRootView = AuthenticatedAPIRootView


router = AuthenticatedAPIRouter()
router.register('mascotas', MascotasViewSet, basename='mascotas')
router.register('clientes', ClientesViewSet, basename='clientes')
router.register(
    'solicitudes-adopcion',
    SolicitudAdopcionViewSet,
    basename='solicitudes-adopcion',
)

urlpatterns = [
    path('token/', AdminTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('sync/', sincronizar_registros, name='api_sync'),
    path('', include(router.urls)),
]
