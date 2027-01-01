from django.db.models import F, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsOwner, IsOwnerOrReadOnly
from catalog import services
from catalog.models import Product, StockMovement, Tag
from catalog.serializers import (
    AdjustmentSerializer,
    EntrySerializer,
    MovementSerializer,
    OwnerProductSerializer,
    ProductCreateSerializer,
    ProductFilterSerializer,
    ProductUpdateSerializer,
    SellerProductSerializer,
    TagSerializer,
)


def is_owner(request):
    return request.user.role == User.Role.OWNER


def validated(serializer_class, data, **kwargs):
    serializer = serializer_class(data=data, **kwargs)
    serializer.is_valid(raise_exception=True)
    return serializer.validated_data


class TagListView(generics.ListCreateAPIView):
    permission_classes = [IsOwnerOrReadOnly]
    pagination_class = None
    queryset = Tag.objects.all()
    serializer_class = TagSerializer


class TagDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsOwnerOrReadOnly]
    queryset = Tag.objects.all()
    serializer_class = TagSerializer


class ProductListView(generics.ListAPIView):
    permission_classes = [IsOwnerOrReadOnly]

    def get_serializer_class(self):
        return OwnerProductSerializer if is_owner(self.request) else SellerProductSerializer

    def get_queryset(self):
        filters = validated(ProductFilterSerializer, self.request.query_params)
        show_deleted = filters.get("deleted", False) and is_owner(self.request)
        products = Product.objects.filter(is_active=not show_deleted).prefetch_related("tags")
        if search := filters.get("search"):
            products = products.filter(Q(name__icontains=search) | Q(sku__icontains=search))
        for tag_id in filters.get("tag", []):  # Con varias etiquetas, tiene que tener todas.
            products = products.filter(tags=tag_id)
        if filters.get("restock"):
            products = products.filter(stock__lte=F("min_stock"))
        return products

    def post(self, request):
        data = validated(ProductCreateSerializer, request.data)
        product = services.create_product(user=request.user, **data)
        return Response(OwnerProductSerializer(product).data, status=status.HTTP_201_CREATED)


class ProductDetailView(APIView):
    permission_classes = [IsOwnerOrReadOnly]

    def get(self, request, pk):
        product = get_object_or_404(Product, pk=pk, is_active=True)
        serializer = OwnerProductSerializer if is_owner(request) else SellerProductSerializer
        return Response(serializer(product).data)

    def patch(self, request, pk):
        product = get_object_or_404(Product, pk=pk, is_active=True)
        data = validated(ProductUpdateSerializer, request.data, instance=product, partial=True)
        return Response(OwnerProductSerializer(services.update_product(product, **data)).data)

    def delete(self, request, pk):
        product = get_object_or_404(Product, pk=pk, is_active=True)
        services.set_product_active(product, False)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProductRestoreView(APIView):
    permission_classes = [IsOwner]

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk, is_active=False)
        return Response(OwnerProductSerializer(services.set_product_active(product, True)).data)


class EntryView(APIView):
    permission_classes = [IsOwner]

    def post(self, request, pk):
        data = validated(EntrySerializer, request.data)
        product = services.register_entry(product_id=pk, user=request.user, **data)
        return Response(OwnerProductSerializer(product).data, status=status.HTTP_201_CREATED)


class AdjustmentView(APIView):
    permission_classes = [IsOwner]

    def post(self, request, pk):
        data = validated(AdjustmentSerializer, request.data)
        product = services.adjust_stock(product_id=pk, user=request.user, **data)
        return Response(OwnerProductSerializer(product).data)


class MovementListView(generics.ListAPIView):
    permission_classes = [IsOwner]
    serializer_class = MovementSerializer

    def get_queryset(self):
        product = get_object_or_404(Product, pk=self.kwargs["pk"])
        return StockMovement.objects.filter(product=product).select_related("user", "entry")
