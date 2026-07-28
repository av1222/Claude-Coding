from rest_framework.routers import DefaultRouter

from .views import InventoryItemViewSet, StockMovementViewSet

router = DefaultRouter(trailing_slash=False)
router.register("inventory-items", InventoryItemViewSet, basename="inventoryitem")
router.register("stock-movements", StockMovementViewSet, basename="stockmovement")

urlpatterns = router.urls
