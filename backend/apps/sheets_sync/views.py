from rest_framework.response import Response
from rest_framework.views import APIView

from services.sheets_sync import SheetsNotConfiguredError, apply_bulk_import, export_stock_snapshot, preview_bulk_import

from .models import ImportBatch
from .permissions import IsOwner
from .serializers import ImportBatchSerializer


class ExportStockSnapshotView(APIView):
    permission_classes = [IsOwner]

    def post(self, request):
        try:
            result = export_stock_snapshot()
        except SheetsNotConfiguredError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(result)


class PreviewBulkImportView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        try:
            diff = preview_bulk_import()
        except SheetsNotConfiguredError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response({"diff": diff})


class ApplyBulkImportView(APIView):
    permission_classes = [IsOwner]

    def post(self, request):
        try:
            batch = apply_bulk_import(created_by=request.user)
        except SheetsNotConfiguredError as exc:
            return Response({"detail": str(exc)}, status=400)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response(ImportBatchSerializer(batch).data, status=201)


class ImportBatchListView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        batches = ImportBatch.objects.all()[:50]
        return Response(ImportBatchSerializer(batches, many=True).data)
