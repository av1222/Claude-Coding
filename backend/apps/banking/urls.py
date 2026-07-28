from rest_framework.routers import DefaultRouter

from .views import BankAccountViewSet

router = DefaultRouter(trailing_slash=False)
router.register("bank-accounts", BankAccountViewSet, basename="bankaccount")

urlpatterns = router.urls
