
from django.core.cache import cache
from rest_framework import viewsets, permissions
from rest_framework.response import Response
from django.db.models import Prefetch, Q
from .models import Category, Product
from .serializers import CategorySerializer, ProductSerializer

CACHE_TIMEOUT = 3600

class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return request.user and request.user.is_staff

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]

    def list(self, request, *args, **kwargs):
        key = "categories:list"
        data = cache.get(key)
        if not data:
            qs = Category.objects.all()
            data = CategorySerializer(qs, many=True).data
            cache.set(key, data, CACHE_TIMEOUT)
        return Response(data)

    def perform_create(self, serializer):
        obj = serializer.save()
        cache.delete("categories:list")

    def perform_update(self, serializer):
        obj = serializer.save()
        cache.delete("categories:list")

    def perform_destroy(self, instance):
        instance.delete()
        cache.delete("categories:list")

class ProductViewSet(viewsets.ModelViewSet):
    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]

    def get_queryset(self):
        qs = Product.objects.select_related("category")
        # Filters
        category_id = self.request.query_params.get("category")
        min_price = self.request.query_params.get("min_price")
        max_price = self.request.query_params.get("max_price")
        in_stock = self.request.query_params.get("in_stock")

        if category_id:
            qs = qs.filter(category_id=category_id)
        if min_price:
            qs = qs.filter(price__gte=min_price)
        if max_price:
            qs = qs.filter(price__lte=max_price)
        if in_stock in ("1","true","True"):
            qs = qs.filter(stock__gt=0)
        if in_stock in ("0","false","False"):
            qs = qs.filter(stock=0)

        return qs

    def list(self, request, *args, **kwargs):
        key = f"products:list:{request.get_full_path()}"
        data = cache.get(key)
        if data:
            return Response(data)
        response = super().list(request, *args, **kwargs)
        cache.set(key, response.data, CACHE_TIMEOUT)
        return response

    def perform_create(self, serializer):
        obj = serializer.save()
        cache.clear()

    def perform_update(self, serializer):
        obj = serializer.save()
        cache.clear()

    def perform_destroy(self, instance):
        instance.delete()
        cache.clear()
