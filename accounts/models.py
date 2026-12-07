from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Shop user. Staff (`is_staff`) are admins; everyone else is a customer."""

    email = models.EmailField("email address", unique=True)

    def __str__(self):
        return self.get_full_name() or self.username
