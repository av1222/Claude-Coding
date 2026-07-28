from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

# (app_label, model_name, [codename_actions]) — codenames are looked up rather than
# assumed to exist, so this command is safe to re-run as later phases add the
# inventory/sales/purchases/payments models and this list grows to cover them.
ROLE_PERMISSIONS = {
    "Accountant": [
        ("coa", "account", ["view", "add", "change"]),
        ("coa", "journalentry", ["view", "add", "change"]),
        ("coa", "journalline", ["view", "add", "change"]),
        ("parties", "party", ["view", "add", "change"]),
        ("banking", "bankaccount", ["view", "add", "change"]),
        ("purchases", "purchasebill", ["view", "add"]),
        ("purchases", "purchasebillline", ["view", "add"]),
        ("sales", "salesinvoice", ["view", "add"]),
        ("sales", "salesinvoiceline", ["view", "add"]),
        ("payments", "payment", ["view", "add"]),
        ("payments", "paymentallocation", ["view", "add"]),
    ],
    "Sales": [
        ("parties", "party", ["view", "add", "change"]),
        ("coa", "account", ["view"]),
        ("inventory", "inventoryitem", ["view"]),
        ("sales", "salesinvoice", ["view", "add"]),
        ("sales", "salesinvoiceline", ["view", "add"]),
    ],
    "Warehouse": [
        ("inventory", "inventoryitem", ["view", "add", "change"]),
        ("inventory", "stockmovement", ["view", "add"]),
    ],
}


class Command(BaseCommand):
    help = "Idempotently creates the Owner/Accountant/Sales/Warehouse RBAC groups and assigns permissions."

    def handle(self, *args, **options):
        owner_group, _ = Group.objects.get_or_create(name="Owner")
        owner_group.permissions.set(Permission.objects.all())
        self.stdout.write(self.style.SUCCESS(f"Owner: granted all {Permission.objects.count()} permissions"))

        for role_name, rules in ROLE_PERMISSIONS.items():
            group, _ = Group.objects.get_or_create(name=role_name)
            perms = []
            for app_label, model_name, actions in rules:
                for action in actions:
                    codename = f"{action}_{model_name}"
                    try:
                        perms.append(
                            Permission.objects.get(
                                content_type__app_label=app_label, codename=codename
                            )
                        )
                    except Permission.DoesNotExist:
                        self.stdout.write(
                            self.style.WARNING(
                                f"  skipping {app_label}.{codename} (model not migrated yet)"
                            )
                        )
            group.permissions.set(perms)
            self.stdout.write(self.style.SUCCESS(f"{role_name}: assigned {len(perms)} permission(s)"))
