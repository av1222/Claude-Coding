from rest_framework.routers import DefaultRouter

from .views import AccountViewSet, JournalEntryViewSet

router = DefaultRouter(trailing_slash=False)
router.register("accounts", AccountViewSet, basename="account")
router.register("journal-entries", JournalEntryViewSet, basename="journalentry")

urlpatterns = router.urls
