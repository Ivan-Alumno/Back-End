from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver

from MascotasAPI.permissions import user_can_manage_api
from MascotasAPI.tokens import create_access_token


@receiver(user_logged_in, dispatch_uid='mascotas_api_issue_admin_access_token')
def issue_admin_access_token(sender, request, user, **kwargs):
    if not hasattr(request, 'session'):
        return

    if user_can_manage_api(user):
        request.session['api_access_token'] = create_access_token(user)
    else:
        request.session.pop('api_access_token', None)
