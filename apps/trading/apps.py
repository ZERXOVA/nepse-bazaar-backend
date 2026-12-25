from django.apps import AppConfig


class TradingConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.trading"

    def ready(self):
        from services import market_data

        from .engine import process_pending

        market_data.on_new_prices(process_pending)  # recheck orders when prices refresh
