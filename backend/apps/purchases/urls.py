from rest_framework.routers import DefaultRouter

from .views import PurchaseBillViewSet

router = DefaultRouter(trailing_slash=False)
router.register("purchase-bills", PurchaseBillViewSet, basename="purchasebill")

urlpatterns = router.urls
