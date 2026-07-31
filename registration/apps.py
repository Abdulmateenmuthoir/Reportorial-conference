from django.apps import AppConfig


class RegistrationConfig(AppConfig):
    name = 'registration'

    def ready(self):
        from . import checks  # noqa: F401  (registers the mail check)
