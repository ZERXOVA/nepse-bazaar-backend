from django.urls import path

from . import views

urlpatterns = [
    path("", views.WalletView.as_view()),
    path("transactions/", views.TransactionList.as_view()),
    path("deposit/", views.DepositView.as_view()),
    path("withdraw/", views.WithdrawView.as_view()),
    path("reset/", views.ResetView.as_view()),
]
