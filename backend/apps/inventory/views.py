from rest_framework import mixins, permissions, viewsets
from rest_framework.response import Response

from services.inventory import InsufficientStockError, record_stock_movement

from .models import InventoryItem, StockMovement
from .serializers import (
    InventoryItemSerializer,
    StockMovementCreateSerializer,
    StockMovementSerializer,
)


class InventoryItemViewSet(viewsets.ModelViewSet):
    queryset = InventoryItem.objects.all()
    serializer_class = InventoryItemSerializer
    permission_classes = [permissions.DjangoModelPermissions]


class StockMovementViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    queryset = StockMovement.objects.select_related("item").all()
    permission_classes = [permissions.DjangoModelPermissions]

    def get_serializer_class(self):
        if self.action == "create":
            return StockMovementCreateSerializer
        return StockMovementSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            movement = record_stock_movement(
                item=data["item"],
                qty=data["qty"],
                unit_cost=data.get("unit_cost"),
                movement_type=data["movement_type"],
                note=data.get("note", ""),
                created_by=request.user,
            )
        except InsufficientStockError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(StockMovementSerializer(movement).data, status=201)
