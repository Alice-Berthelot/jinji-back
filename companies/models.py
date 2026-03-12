import uuid
from django.db import models


class Company(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=255)

    registration_number = models.CharField(
        max_length=100,
        unique=True
    )

    def __str__(self):
        return self.name

    class Meta:
        db_table = "company"
        verbose_name = "company"
        verbose_name_plural = "Companies"
        ordering = ["name"]
