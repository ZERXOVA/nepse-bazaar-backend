from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.trading import engine

from .models import Wallet, WalletTransaction
from .serializers import DepositSerializer, TransactionSerializer, WalletSerializer
from .services import locked_wallet, record


class WalletView(APIView):
    """GET the wallet. PATCH {"simulate_charges": true/false} to save the preference."""

    def get(self, request):
        engine.process_pending(request.user)
        return Response(WalletSerializer(Wallet.objects.get(user=request.user)).data)

    @transaction.atomic
    def patch(self, request):
        wallet = locked_wallet(request.user)
        serializer = WalletSerializer(wallet, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class TransactionList(generics.ListAPIView):
    serializer_class = TransactionSerializer

    def get_queryset(self):
        return WalletTransaction.objects.filter(wallet__user=self.request.user)


class DepositView(APIView):
    def post(self, request):
        serializer = DepositSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            wallet = locked_wallet(request.user)
            record(wallet, WalletTransaction.Type.DEPOSIT, serializer.validated_data["amount"], "Virtual deposit")
        return Response(WalletSerializer(wallet).data)


class WithdrawView(APIView):
    """Only cash that is not reserved for pending orders can be withdrawn."""

    def post(self, request):
        serializer = DepositSerializer(data=request.data)  # same amount rules
        serializer.is_valid(raise_exception=True)
        amount = serializer.validated_data["amount"]
        with transaction.atomic():
            wallet = locked_wallet(request.user)
            if amount > wallet.available:
                raise ValidationError({"amount": f"You can withdraw up to Rs {wallet.available}."})
            record(wallet, WalletTransaction.Type.WITHDRAW, -amount, "Virtual withdrawal")
        return Response(WalletSerializer(wallet).data)


class ResetView(APIView):
    """Cancel pending orders, remove holdings and restore the starting balance."""

    @transaction.atomic
    def post(self, request):
        wallet = locked_wallet(request.user)
        engine.cancel_all(request.user, wallet)
        request.user.holdings.all().delete()
        wallet.reset_at = timezone.now()
        record(wallet, WalletTransaction.Type.RESET, settings.INITIAL_BALANCE - wallet.balance, "Wallet reset")
        return Response(WalletSerializer(wallet).data)
