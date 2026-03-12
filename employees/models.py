from django.db import models

import uuid
from django.db import models
from django.conf import settings


class Employee(models.Model):

    class Status(models.TextChoices):
        INTERNAL = "internal", "Internal"
        EXTERNAL = "external", "External"
        DIRECTOR = "director", "Director"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    family_name = models.CharField(max_length=150)
    first_name = models.CharField(max_length=150)

    seniority_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.INTERNAL
    )

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="employee",
        blank=True,
        null=True 
    )

    
    @property
    def full_name(self):
        return f"{self.first_name} {self.family_name}"
    
    def __str__(self):
        return self.full_name

    class Meta:
        db_table = "employee"
        ordering = ["family_name", "first_name"]
