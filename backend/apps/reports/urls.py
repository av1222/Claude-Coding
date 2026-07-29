from django.urls import path

from .views import (
    AgingReportView,
    BalanceSheetView,
    LedgerStatementView,
    PartyBalancesView,
    ProfitAndLossView,
    StockValuationView,
)

urlpatterns = [
    path("ledger/<int:account_id>", LedgerStatementView.as_view(), name="ledger-statement"),
    path("stock-valuation", StockValuationView.as_view(), name="stock-valuation"),
    path("aging/<str:kind>", AgingReportView.as_view(), name="aging-report"),
    path("profit-and-loss", ProfitAndLossView.as_view(), name="profit-and-loss"),
    path("balance-sheet", BalanceSheetView.as_view(), name="balance-sheet"),
    path("party-balances", PartyBalancesView.as_view(), name="party-balances"),
]
