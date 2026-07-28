from django.contrib import admin

from .models import Account, JournalEntry, JournalLine


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "type", "parent", "is_group", "is_active")
    list_filter = ("type", "is_group", "is_active")
    search_fields = ("code", "name")


class JournalLineInline(admin.TabularInline):
    model = JournalLine
    extra = 2


@admin.register(JournalEntry)
class JournalEntryAdmin(admin.ModelAdmin):
    list_display = ("id", "date", "narration", "source_type", "posted_at", "created_by")
    list_filter = ("source_type",)
    readonly_fields = ("posted_at", "reverses", "created_by", "created_at")
    inlines = [JournalLineInline]

    def has_change_permission(self, request, obj=None):
        # Posted entries are immutable — corrections must be reversing entries, not edits.
        if obj is not None and obj.is_posted:
            return False
        return super().has_change_permission(request, obj)
