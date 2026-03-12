import uuid
from django.db import models


class Position(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    company = models.ForeignKey("companies.Company", on_delete=models.PROTECT)
    label = models.CharField(max_length=255)
    cba = models.ForeignKey("rules.CollectiveBargainingAgreement", on_delete=models.PROTECT)
    cba_position = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = "position"

    def __str__(self):
        return f"{self.label} ({self.company})"


class EmploymentContract(models.Model):

    class ContractType(models.TextChoices):
        APPRENTICESHIP = "apprenticeship", "Apprenticeship"
        PROFESSIONAL_TRAINING = "professional_training", "Professional training"
        PERMANENT = "permanent", "Permanent contract"
        FIXED_TERM = "fixed_term", "Fixed-term contract"
        EXECUTIVE_MANDATE = "executive_mandate", "Executive mandate"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    contract_type = models.CharField(
        max_length=50,
        choices=ContractType.choices
    )

    start_date = models.DateField()

    end_date = models.DateField(
        null=True,
        blank=True
    )

    ground = models.CharField(max_length=255, null=True, blank=True)

    employee = models.ForeignKey(
        "employees.Employee",
        on_delete=models.PROTECT,
        related_name="contracts"
    )

    company = models.ForeignKey(
        "companies.Company",
        on_delete=models.PROTECT,
        related_name="contracts"
    )

    department = models.ForeignKey(
        "organization.Department", 
        on_delete=models.PROTECT, 
        null=True, blank=True
    )
    
    collective_bargaining_agreement = models.ForeignKey(
        "rules.CollectiveBargainingAgreement",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contracts"
    )

    position = models.ForeignKey(
        Position, 
        on_delete=models.PROTECT,
        null=True,
        blank=True
    )

    class Meta:
        db_table = "employment_contract"
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.employee} - {self.contract_type}"
    

class ExternalContract(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    start_date = models.DateField()

    end_date = models.DateField()

    employee = models.ForeignKey(
        "employees.Employee",
        on_delete=models.PROTECT,
        related_name="external_contracts"
    )

    client_company = models.ForeignKey(
        "companies.Company",
        on_delete=models.PROTECT,
        related_name="external_contracts"
    )

    employer_company = models.CharField(max_length=255)

    label = models.CharField(max_length=255)

    class Meta:
        db_table = "external_contract"
        ordering = ["-start_date"]

    def __str__(self):
        return f"{self.employee} - External contract"
