from datetime import timedelta

from django.db.models import Count, Q, Sum
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsOwner, is_owner
from config.dates import day_start
from config.validation import validated
from sales import services
from sales.models import Customer, Sale, SaleItem
from sales.serializers import (
    CustomerFilterSerializer,
    CustomerProductSerializer,
    CustomerWriteSerializer,
    OwnerCustomerSerializer,
    OwnerSaleSerializer,
    SaleFilterSerializer,
    SaleWriteSerializer,
    SellerCustomerSerializer,
    SellerSaleSerializer,
)


def customers_with_count():
    completed = Q(sales__status=Sale.Status.COMPLETED)
    # Al agrupar, Django descarta el orden del modelo: sin esto las páginas salen mezcladas.
    return Customer.objects.annotate(purchase_count=Count("sales", filter=completed)).order_by(
        "name", "id"
    )


def completed_sales():
    return (
        Sale.objects.filter(status=Sale.Status.COMPLETED)
        .select_related("customer", "seller")
        .prefetch_related("items__product")
    )


class CustomerListView(generics.ListAPIView):
    """`seller` también elige y crea clientes, porque lo necesita al vender."""

    def get_serializer_class(self):
        return OwnerCustomerSerializer if is_owner(self.request) else SellerCustomerSerializer

    def get_queryset(self):
        filters = validated(CustomerFilterSerializer, self.request.query_params)
        show_deleted = filters.get("deleted", False) and is_owner(self.request)
        customers = customers_with_count().filter(is_active=not show_deleted)
        if search := filters.get("search"):
            customers = customers.filter(Q(name__icontains=search) | Q(phone__icontains=search))
        return customers

    def post(self, request):
        customer = Customer.objects.create(**validated(CustomerWriteSerializer, request.data))
        customer = customers_with_count().get(pk=customer.pk)
        data = self.get_serializer(customer).data
        return Response(data, status=status.HTTP_201_CREATED)


class CustomerDetailView(APIView):
    permission_classes = [IsOwner]

    def get_customer(self, pk):
        return get_object_or_404(customers_with_count(), pk=pk, is_active=True)

    def get(self, request, pk):
        return Response(OwnerCustomerSerializer(self.get_customer(pk)).data)

    def patch(self, request, pk):
        customer = self.get_customer(pk)
        serializer = CustomerWriteSerializer(customer, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        return Response(OwnerCustomerSerializer(serializer.save()).data)

    def delete(self, request, pk):
        customer = self.get_customer(pk)
        customer.is_active = False
        customer.save(update_fields=["is_active"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class CustomerRestoreView(APIView):
    permission_classes = [IsOwner]

    def post(self, request, pk):
        customer = get_object_or_404(customers_with_count(), pk=pk, is_active=False)
        customer.is_active = True
        customer.save(update_fields=["is_active"])
        return Response(OwnerCustomerSerializer(customer).data)


class CustomerProductsView(generics.ListAPIView):
    """Productos que llevó un cliente, sin contar las ventas eliminadas."""

    permission_classes = [IsOwner]
    serializer_class = CustomerProductSerializer

    def get_queryset(self):
        customer = get_object_or_404(Customer, pk=self.kwargs["pk"])
        return (
            SaleItem.objects.filter(sale__customer=customer, sale__status=Sale.Status.COMPLETED)
            .values("product_id", "product__name")
            .annotate(total_quantity=Sum("quantity"))
            .order_by("-total_quantity", "product_id")
        )


class SaleListView(generics.ListAPIView):
    serializer_class = OwnerSaleSerializer

    def get_permissions(self):
        # Vender puede cualquiera con sesión; ver las ventas, solo el dueño.
        return [IsAuthenticated()] if self.request.method == "POST" else [IsOwner()]

    def get_queryset(self):
        filters = validated(SaleFilterSerializer, self.request.query_params)
        sales = completed_sales()
        if "customer" in filters:
            sales = sales.filter(customer=filters["customer"])
        if "start" in filters:
            sales = sales.filter(created_at__gte=day_start(filters["start"]))
        if "end" in filters:  # El último día entra completo.
            sales = sales.filter(created_at__lt=day_start(filters["end"]) + timedelta(days=1))
        return sales

    def post(self, request):
        data = validated(SaleWriteSerializer, request.data)
        sale = services.create_sale(seller=request.user, **data)
        serializer = OwnerSaleSerializer if is_owner(request) else SellerSaleSerializer
        return Response(serializer(sale).data, status=status.HTTP_201_CREATED)


class SaleDetailView(APIView):
    permission_classes = [IsOwner]

    def get(self, request, pk):
        return Response(OwnerSaleSerializer(get_object_or_404(completed_sales(), pk=pk)).data)

    def delete(self, request, pk):
        services.void_sale(sale_id=pk, user=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)
