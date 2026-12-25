from django.contrib.auth.models import User

from apps.trading.models import Order, Trade


def dashboard_callback(request, context):
    context["cards"] = [
        ("Users", User.objects.count()),
        ("Pending orders", Order.objects.filter(status=Order.Status.PENDING).count()),
        ("Executed trades", Trade.objects.count()),
    ]
    return context
