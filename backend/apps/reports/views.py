from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.coa.models import Account

from .services import (
    aging_report,
    balance_sheet,
    ledger_statement,
    party_balances,
    profit_and_loss,
    stock_valuation,
)


class LedgerStatementView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, account_id):
        account = get_object_or_404(Account, pk=account_id)
        date_from = request.query_params.get("date_from") or None
        date_to = request.query_params.get("date_to") or None
        return Response(ledger_statement(account, date_from=date_from, date_to=date_to))


class StockValuationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(stock_valuation())


class AgingReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, kind):
        if kind not in ("receivable", "payable"):
            return Response({"detail": "kind must be 'receivable' or 'payable'"}, status=400)
        return Response(aging_report(kind))


class ProfitAndLossView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        if not date_from or not date_to:
            return Response({"detail": "date_from and date_to are required"}, status=400)
        return Response(profit_and_loss(date_from, date_to))


class BalanceSheetView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        as_of = request.query_params.get("as_of") or None
        return Response(balance_sheet(as_of))


class PartyBalancesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        as_of = request.query_params.get("as_of") or None
        return Response(party_balances(as_of))
