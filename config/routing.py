
from django.urls import re_path
from orders.consumers import OrderStatusConsumer

websocket_urlpatterns = [
    re_path(r"ws/orders/$", OrderStatusConsumer.as_asgi()),
]
