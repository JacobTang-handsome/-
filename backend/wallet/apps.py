from django.apps import AppConfig


class WalletConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'wallet'
    verbose_name = '钱包'

    def ready(self):
        from django.contrib.auth import get_user_model
        from django.db.models.signals import post_save

        from .models import Wallet

        User = get_user_model()

        def create_wallet(sender, instance, created, **kwargs):
            if created:
                Wallet.objects.get_or_create(user=instance)

        post_save.connect(create_wallet, sender=User)
