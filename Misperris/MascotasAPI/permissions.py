from django.contrib.auth import get_user_model
from rest_framework.permissions import BasePermission

from MascotasAPP.permissions import is_site_admin


def user_can_manage_api(user):
    return user.is_authenticated and (user.is_staff or is_site_admin(user))


class IsAPIAdmin(BasePermission):
    def has_permission(self, request, view):
        return user_can_manage_api(request.user)


class IsAPIAdminOrWebAdmin(BasePermission):
    def has_permission(self, request, view):
        if user_can_manage_api(request.user):
            return True

        user_id = request.session.get('_auth_user_id')
        if not user_id:
            return False

        user = get_user_model().objects.filter(pk=user_id).first()
        return user_can_manage_api(user) if user else False
