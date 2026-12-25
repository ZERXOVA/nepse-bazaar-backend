from django.urls import path

from . import views

urlpatterns = [
    path("buy/", views.PlaceOrderView.as_view(side="BUY")),
    path("sell/", views.PlaceOrderView.as_view(side="SELL")),
    path("preview/", views.PreviewView.as_view()),
    path("history/", views.OrderList.as_view(executed_only=True)),
    path("orders/", views.OrderList.as_view()),
    path("orders/<int:pk>/", views.OrderDetail.as_view()),
]
