from rest_framework import mixins, permissions, viewsets
from rest_framework.response import Response

from services.inventory import InsufficientStockError
from services.sales import post_sales_invoice

from .models import SalesInvoice
from .serializers import SalesInvoiceCreateSerializer, SalesInvoiceSerializer


class SalesInvoiceViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Invoices post atomically on creation and are immutable afterwards (see
    services/sales.py) — no update/destroy actions exposed here."""

    queryset = SalesInvoice.objects.prefetch_related("lines").select_related("customer").all()
    permission_classes = [permissions.DjangoModelPermissions]

    def get_serializer_class(self):
        if self.action == "create":
            return SalesInvoiceCreateSerializer
        return SalesInvoiceSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            invoice = post_sales_invoice(
                customer=data["customer"],
                date=data["date"],
                invoice_number=data.get("invoice_number", ""),
                due_date=data.get("due_date"),
                lines=data["lines"],
                created_by=request.user,
            )
        except InsufficientStockError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(SalesInvoiceSerializer(invoice).data, status=201)
