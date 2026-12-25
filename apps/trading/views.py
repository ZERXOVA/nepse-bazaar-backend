from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView

from . import engine
from .models import Order
from .serializers import (EditOrderSerializer, OrderDetailSerializer, OrderSerializer,
                          PlaceOrderSerializer, PreviewSerializer)


class PlaceOrderView(APIView):
    side = None

    def post(self, request):
        serializer = PlaceOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = engine.place_order(request.user, side=self.side, **serializer.validated_data)
        return Response(OrderSerializer(order).data, status=201)


class PreviewView(APIView):
    def post(self, request):
        serializer = PreviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(engine.preview(request.user, **serializer.validated_data))


class OrderList(generics.ListAPIView):
    """Optional filters: ?status=PENDING|EXECUTED|CANCELLED and ?symbol="""
    serializer_class = OrderSerializer
    executed_only = False

    def get_queryset(self):
        engine.process_pending(self.request.user)
        orders = Order.objects.filter(user=self.request.user).select_related("trade")
        params = self.request.query_params
        if self.executed_only:
            orders = orders.filter(status=Order.Status.EXECUTED)
        elif params.get("status"):
            orders = orders.filter(status=params["status"].upper())
        if params.get("symbol"):
            orders = orders.filter(symbol=params["symbol"].upper())
        return orders


class OrderDetail(generics.RetrieveAPIView):
    serializer_class = OrderDetailSerializer

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)

    def patch(self, request, pk):
        serializer = EditOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = engine.edit_order(request.user, pk, **serializer.validated_data)
        return Response(OrderDetailSerializer(order).data)

    def delete(self, request, pk):
        return Response(OrderDetailSerializer(engine.cancel_order(request.user, pk)).data)
