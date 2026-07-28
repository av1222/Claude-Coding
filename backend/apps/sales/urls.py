from rest_framework.routers import DefaultRouter

from .views import SalesInvoiceViewSet

router = DefaultRouter(trailing_slash=False)
router.register("sales-invoices", SalesInvoiceViewSet, basename="salesinvoice")

urlpatterns = router.urls
