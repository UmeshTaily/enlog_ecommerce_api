
from decimal import Decimal
from django.db import transaction
from django.db.models import F, Sum
from rest_framework import generics, viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from catalog.models import Product
from .models import CartItem, Order, OrderItem
from .serializers import CartItemSerializer, OrderSerializer
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer

class CartItemViewSet(viewsets.ModelViewSet):
    serializer_class = CartItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CartItem.objects.filter(user=self.request.user).select_related("product","product__category")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def perform_update(self, serializer):
        serializer.save(user=self.request.user)

    def perform_destroy(self, instance):
        instance.delete()

    @action(detail=False, methods=["post"])
    def clear(self, request):
        self.get_queryset().delete()
        return Response({"detail":"cart cleared"})

class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = Order.objects.prefetch_related("items__product", "items__product__category")
        if self.request.user.is_staff:   # admin users
            return qs
        return qs.filter(user=self.request.user)

    @action(detail=False, methods=["post"])
    def place(self, request):
        cart_items = CartItem.objects.filter(user=request.user).select_related("product")
        if not cart_items.exists():
            return Response({"detail":"cart is empty"}, status=400)

        with transaction.atomic():
            order = Order.objects.create(user=request.user, status="pending")
            total = Decimal("0.00")
            for ci in cart_items:
                if ci.quantity > ci.product.stock:
                    return Response({"detail": f"Not enough stock for {ci.product.name}"}, status=400)
                OrderItem.objects.create(order=order, product=ci.product, quantity=ci.quantity, price=ci.product.price)
                ci.product.stock = F("stock") - ci.quantity
                ci.product.save()
                total += ci.product.price * ci.quantity
            order.total_price = total
            order.save()
            cart_items.delete()

        # notify via websocket group
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(f"user_{request.user.id}", {"type":"order.event","message":f"Order {order.id} placed","status":order.status})

        return Response(OrderSerializer(order).data, status=201)

    @action(detail=True, methods=["post"], permission_classes=[permissions.IsAdminUser])
    def set_status(self, request, pk=None):
        order = self.get_object()
        new_status = request.data.get("status")
        allowed = {"pending","shipped","delivered"}
        if new_status not in allowed:
            return Response({"detail":"invalid status"}, status=400)
        order.status = new_status
        order.save()

        # notify user
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(f"user_{order.user.id}", {"type":"order.event","message":f"Order {order.id} {new_status}","status":order.status})

        return Response(OrderSerializer(order).data)
