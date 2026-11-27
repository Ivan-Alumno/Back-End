from django.urls import include, path
from django.contrib.auth import get_user_model
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import AccessToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from MascotasAPI.views import (
    ClientesViewSet,
    MascotasViewSet,
    SolicitudAdopcionViewSet,
    sincronizar_registros,
)
from MascotasAPI.permissions import user_can_manage_api
from MascotasAPI.tokens import create_access_token


class AdminTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        if not user_can_manage_api(self.user):
            raise AuthenticationFailed('Solo los administradores pueden usar la API.')
        return data


class AdminTokenObtainPairView(TokenObtainPairView):
    serializer_class = AdminTokenObtainPairSerializer


class PublicAPIRootView(DefaultRouter.APIRootView):
    permission_classes = (AllowAny,)

    def get(self, request, *args, **kwargs):
        response = super().get(request, *args, **kwargs)
        user = request.user
        if not user.is_authenticated:
            user_id = request.session.get('_auth_user_id')
            user = (
                get_user_model().objects.filter(pk=user_id).first()
                if user_id
                else None
            )
        if user is None or not user_can_manage_api(user):
            return response

        access_token = request.session.get('api_access_token')
        try:
            if access_token:
                token = AccessToken(access_token)
                if str(token['user_id']) != str(user.pk):
                    access_token = None
            else:
                access_token = None
        except (TokenError, KeyError, TypeError):
            access_token = None

        if access_token is None:
            access_token = create_access_token(user)
            request.session['api_access_token'] = access_token

        response.data['access_token'] = access_token
        return response


class PublicAPIRouter(DefaultRouter):
    APIRootView = PublicAPIRootView


router = PublicAPIRouter()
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
