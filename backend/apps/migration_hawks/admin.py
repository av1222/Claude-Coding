from django.contrib import admin

from .models import HawksImportRun


@admin.register(HawksImportRun)
class HawksImportRunAdmin(admin.ModelAdmin):
    list_display = ("id", "kind", "source_file", "dry_run", "row_count", "imported_count", "created_at")
    list_filter = ("kind", "dry_run")
    readonly_fields = [f.name for f in HawksImportRun._meta.fields]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
