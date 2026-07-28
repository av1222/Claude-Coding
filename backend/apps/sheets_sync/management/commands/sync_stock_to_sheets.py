from django.core.management.base import BaseCommand

from services.sheets_sync import SheetsNotConfiguredError, export_stock_snapshot


class Command(BaseCommand):
    help = "Pushes current stock levels to the Google Sheets 'Stock Snapshot' tab. Intended to run nightly via a scheduler/cron job."

    def handle(self, *args, **options):
        try:
            result = export_stock_snapshot()
        except SheetsNotConfiguredError as exc:
            self.stderr.write(self.style.ERROR(str(exc)))
            return
        self.stdout.write(
            self.style.SUCCESS(f"Wrote {result['rows_written']} row(s) to '{result['tab']}'")
        )
