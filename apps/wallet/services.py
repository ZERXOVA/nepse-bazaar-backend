from django.conf import settings

from .models import Wallet, WalletTransaction


def locked_wallet(user):
    """Lock the user's wallet until the transaction ends. Every money or share change takes
    this lock FIRST, so two requests for one user can never run at the same time."""
    return Wallet.objects.select_for_update().get(user=user)


def record(wallet, type, amount, description=""):
    """Change the balance and write the history row. Call inside a transaction."""
    wallet.balance += amount
    wallet.save()
    WalletTransaction.objects.create(wallet=wallet, type=type, amount=amount,
                                     balance_after=wallet.balance, description=description)


def create_wallet(user):
    wallet = Wallet.objects.create(user=user)
    record(wallet, WalletTransaction.Type.INITIAL, settings.INITIAL_BALANCE, "Starting balance")
