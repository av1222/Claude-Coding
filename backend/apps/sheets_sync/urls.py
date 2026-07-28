from django.urls import path

from .views import (
    ApplyBulkImportView,
    ExportStockSnapshotView,
    ImportBatchListView,
    PreviewBulkImportView,
)

urlpatterns = [
    path("sheets-sync/export", ExportStockSnapshotView.as_view(), name="sheets-export"),
    path("sheets-sync/preview-import", PreviewBulkImportView.as_view(), name="sheets-preview-import"),
    path("sheets-sync/apply-import", ApplyBulkImportView.as_view(), name="sheets-apply-import"),
    path("sheets-sync/import-batches", ImportBatchListView.as_view(), name="sheets-import-batches"),
]
