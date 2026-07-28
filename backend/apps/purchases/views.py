from rest_framework import mixins, permissions, viewsets
from rest_framework.response import Response

from services.inventory import InsufficientStockError
from services.purchases import post_purchase_bill

from .models import PurchaseBill
from .serializers import PurchaseBillCreateSerializer, PurchaseBillSerializer


class PurchaseBillViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Bills post atomically on creation and are immutable afterwards (see
    services/purchases.py) — no update/destroy actions exposed here."""

    queryset = PurchaseBill.objects.prefetch_related("lines").select_related("vendor").all()
    permission_classes = [permissions.DjangoModelPermissions]

    def get_serializer_class(self):
        if self.action == "create":
            return PurchaseBillCreateSerializer
        return PurchaseBillSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            bill = post_purchase_bill(
                vendor=data["vendor"],
                date=data["date"],
                bill_number=data.get("bill_number", ""),
                due_date=data.get("due_date"),
                lines=data["lines"],
                created_by=request.user,
            )
        except InsufficientStockError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(PurchaseBillSerializer(bill).data, status=201)
