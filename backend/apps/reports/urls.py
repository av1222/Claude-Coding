from django.urls import path

from .views import LedgerStatementView

urlpatterns = [
    path("ledger/<int:account_id>", LedgerStatementView.as_view(), name="ledger-statement"),
]
