class AccountCodes:
    """Stable codes for well-known accounts other apps hang postings off of.

    These are created once by the `bootstrap_coa` management command and looked
    up by code (never by name/pk) so the rest of the codebase has a fixed
    reference point regardless of how the user renames/reorganizes their tree.
    """

    ASSETS = "1000"
    BANK = "1100"
    CASH = "1110"
    ACCOUNTS_RECEIVABLE = "1200"
    INVENTORY_ASSET = "1300"
    GST_INPUT_TAX = "1400"

    LIABILITIES = "2000"
    ACCOUNTS_PAYABLE = "2100"
    GST_OUTPUT_TAX = "2400"

    EQUITY = "3000"
    OWNER_EQUITY = "3100"

    INCOME = "4000"
    SALES_INCOME = "4100"

    EXPENSES = "5000"
    COGS = "5100"
