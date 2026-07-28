from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model so roles/fields can be extended later without a migration to swap models."""
    phone = models.CharField(max_length=20, blank=True)
