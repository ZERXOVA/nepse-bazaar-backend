from django.apps import AppConfig


class WalletConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.wallet"

    def ready(self):
        from django.conf import settings
        from django.db.models.signals import post_save

        from .services import create_wallet

        def new_user(sender, instance, created, raw=False, **kwargs):
            if created and not raw:
                create_wallet(instance)

        post_save.connect(new_user, sender=settings.AUTH_USER_MODEL, weak=False)
