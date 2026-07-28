from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.coa.models import Account

from .services import ledger_statement


class LedgerStatementView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, account_id):
        account = get_object_or_404(Account, pk=account_id)
        date_from = request.query_params.get("date_from") or None
        date_to = request.query_params.get("date_to") or None
        return Response(ledger_statement(account, date_from=date_from, date_to=date_to))
