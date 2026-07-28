import os

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Creates one initial Owner superuser from DJANGO_SUPERUSER_USERNAME/"
        "EMAIL/PASSWORD env vars, for hosts (e.g. Render's free tier) with no "
        "interactive shell access. No-ops if the user already exists or the "
        "env vars aren't set, so it's safe to run on every deploy."
    )

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")

        if not username or not password:
            self.stdout.write("DJANGO_SUPERUSER_USERNAME/PASSWORD not set — skipping.")
            return

        User = get_user_model()
        if User.objects.filter(username=username).exists():
            self.stdout.write(f"User '{username}' already exists — skipping.")
            return

        user = User.objects.create_superuser(username=username, email=email, password=password)
        owner_group, _ = Group.objects.get_or_create(name="Owner")
        user.groups.add(owner_group)
        self.stdout.write(self.style.SUCCESS(f"Created superuser '{username}' in the Owner group."))
