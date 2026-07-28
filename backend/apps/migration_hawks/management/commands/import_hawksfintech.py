"""
Hawks Fintech data migration — GATED, not yet implemented.

This command is a placeholder until we have, from the user:
  1. A real sample export covering: chart of accounts, party master with
     opening balances, inventory master with opening stock/valuation, and
     transaction/voucher history for at least one reconciled period.
  2. Confirmation of which export format(s) Hawks Fintech actually offers
     (Excel/CSV/Tally-style XML interchange are common for Indian GST tools —
     we don't know which without a real file).
  3. A reconciled trial balance / balance sheet as of the intended cutover
     date, to validate imported opening balances tie out exactly before go-live.

Once that's in hand, this command should:
  - Parse the real export format (openpyxl for .xlsx, csv module for .csv —
    both already in requirements.txt).
  - Map each row to the ledger core (apps.coa.Account, apps.parties.Party,
    apps.inventory.InventoryItem) using the SAME bootstrap accounts as
    everything else (apps.coa.constants.AccountCodes) so migrated data isn't
    a separate system from what Phases 1-7 built.
  - Run in --dry-run mode by default (parse + validate + report diffs, write
    nothing) with a separate --apply flag required to actually commit, mirroring
    the Sheets-sync preview/apply split in services/sheets_sync.py.
  - Record every run (dry-run or applied) as a HawksImportRun for audit.
  - Be idempotent: re-running against the same export should not duplicate data.

Until then, calling this command tells you what's still needed rather than
guessing at a field mapping we have no evidence for.
"""

from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Import data exported from Hawks Fintech. NOT YET IMPLEMENTED — see this file's module docstring."

    def add_arguments(self, parser):
        parser.add_argument("export_file", nargs="?", help="Path to a Hawks Fintech export file")
        parser.add_argument("--apply", action="store_true", help="Actually write data (default is dry-run)")

    def handle(self, *args, **options):
        raise CommandError(
            "Hawks Fintech import isn't implemented yet — it's gated on a real sample "
            "export from Hawks Fintech (chart of accounts, party opening balances, "
            "inventory opening stock, and transaction history for a reconciled period), "
            "confirmation of its export format, and a reconciled trial balance as of the "
            "cutover date. See this command's module docstring for the full requirements."
        )
