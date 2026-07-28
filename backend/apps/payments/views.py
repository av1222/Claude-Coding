from rest_framework import mixins, permissions, viewsets
from rest_framework.response import Response

from services.payments import OverAllocationError, post_payment

from .models import Payment
from .serializers import PaymentCreateSerializer, PaymentSerializer


class PaymentViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """Payments post atomically on creation and are immutable afterwards (see
    services/payments.py) — no update/destroy actions exposed here."""

    queryset = Payment.objects.prefetch_related("allocations").select_related("party", "bank_account").all()
    permission_classes = [permissions.DjangoModelPermissions]

    def get_serializer_class(self):
        if self.action == "create":
            return PaymentCreateSerializer
        return PaymentSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            payment = post_payment(
                direction=data["direction"],
                party=data["party"],
                bank_account=data["bank_account"],
                amount=data["amount"],
                date=data["date"],
                method=data["method"],
                reference=data.get("reference", ""),
                allocations=[
                    {"target": a["target"], "amount": a["amount"]} for a in data.get("allocations", [])
                ],
                created_by=request.user,
            )
        except OverAllocationError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(PaymentSerializer(payment).data, status=201)
