from django.apps import AppConfig


class MascotasapiConfig(AppConfig):
    name = 'MascotasAPI'

    def ready(self):
        from MascotasAPI import signals
