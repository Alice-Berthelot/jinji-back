import uuid
from django.db import models


class CollectiveBargainingAgreement(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=255)

    short_name = models.CharField(
        max_length=100,
        blank=True
    )

    # IDCC French business identification number
    identification_number = models.CharField(
        max_length=50,
        unique=True
    )

    promulgation_date = models.DateField()

    def __str__(self):
        return self.short_name or self.name

    class Meta:
        db_table = "collective_bargaining_agreement"
        ordering = ["name"]


class HRPolicy(models.Model):

    class AcquisitionMode(models.TextChoices):
        BUSINESS_DAYS = "business_days", "Business days"
        WORKING_DAYS = "working_days", "Working days"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    company = models.OneToOneField(
        "companies.Company",
        on_delete=models.CASCADE,
        related_name="hr_policy"
    )

    allow_unpaid_leave = models.BooleanField(default=False)

    acquisition_period_start = models.DateField()
    acquisition_period_end = models.DateField()

    leave_usage_period_start = models.DateField()
    leave_usage_period_end = models.DateField()

    acquisition_mode = models.CharField(
        max_length=20,
        choices=AcquisitionMode.choices,
        default=AcquisitionMode.BUSINESS_DAYS
    )

    requires_manager_approval = models.BooleanField(default=True)
    manager_validation_deadline_days = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    requires_hr_approval = models.BooleanField(default=True)
    hr_validation_deadline_days = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    paper_leave_requests_allowed = models.BooleanField(default=True)
    leave_request_template = models.FileField(
        upload_to="hr_leave_templates/",
        null=True,
        blank=True
    )

    refusal_comment_required = models.BooleanField(default=False)

    class Meta:
        db_table = "hr_policy"
        verbose_name = "HR policy"
        verbose_name_plural = "HR policies"

    def __str__(self):
        return f"HR Policy - {self.company.name}"
    
