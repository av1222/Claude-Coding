from django.apps import AppConfig


class PartiesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.parties'

    def ready(self):
        from . import signals  # noqa: F401
