import uuid
from django.db import models
from companies.models import Company


class Department(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    company = models.ForeignKey(Company, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)

    class Meta:
        db_table = "department"
    
    def __str__(self):
        return self.name


class Team(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    name = models.CharField(max_length=150, blank=True)

    manager = models.ForeignKey(
        "employees.Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="managed_teams"
    )

    employees = models.ManyToManyField(
        "employees.Employee",
        through="EmployeeTeam",
        related_name="teams"
    )

    def __str__(self):
        return self.name

    class Meta:
        db_table = "team"


class EmployeeTeam(models.Model):

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )

    employee = models.ForeignKey(
        "employees.Employee",
        on_delete=models.CASCADE
    )

    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE
    )

    class Meta:
        db_table = "employee_team"
        unique_together = ("employee", "team")

    def __str__(self):
        return f"{self.team.name} - Manager: {self.team.manager.family_name} - Employee: {self.employee.family_name}"
