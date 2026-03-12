import string
import random
import uuid
from django.db import models

def generate_short_id():
    chars = string.ascii_uppercase + string.digits
    return ''.join(random.choices(chars, k=7))


class LeaveBalance(models.Model):

    class LeaveType(models.TextChoices):
        PAID = "paid_leave", "Paid leave"

    class PeriodKey(models.TextChoices):
        P2024_2025 = "2024-2025", "2024/2025"
        P2025_2026 = "2025-2026", "2025/2026"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    employee = models.ForeignKey(
        "employees.Employee",
        on_delete=models.PROTECT,
        related_name="leave_balances"
    )

    leave_type = models.CharField(
        max_length=50,
        choices=LeaveType.choices
    )

    acquisition_start = models.DateField()
    acquisition_end = models.DateField()

    period_key = models.CharField(
        max_length=10,
        choices=PeriodKey.choices
    )  

    acquired_days = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    used_days = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0
    )

    @property
    def remaining_days(self):
        return self.acquired_days - self.used_days
    
    @property
    def period_label(self):
        return self.period_key

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["employee", "leave_type", "period_key"],
                name="unique_leave_balance_per_period"
            )
        ]
    
    def __str__(self):
        return f"{self.employee.first_name} {self.employee.family_name} ({self.period_key})"
    

class Leave(models.Model):

    class LeaveType(models.TextChoices):
        PAID = "paid_leave", "Paid leave"
        UNPAID = "unpaid_leave", "Unpaid leave"
        SICK = "sick_leave", "Sick leave"

    class Period(models.TextChoices):
        AM = "am", "Morning"
        PM = "pm", "Afternoon"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    employee = models.ForeignKey(
        "employees.Employee",
        on_delete=models.PROTECT,
        related_name="leaves"
    )

    leave_type = models.CharField(
        max_length=50,
        choices=LeaveType.choices
    )

    start_date = models.DateField()
    start_period = models.CharField(max_length=2, choices=Period.choices)

    end_date = models.DateField()
    end_period = models.CharField(max_length=2, choices=Period.choices)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )

    request = models.OneToOneField(
        "LeaveRequest",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="leave"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    created_by = models.ForeignKey(
        "employees.Employee",
        on_delete=models.PROTECT,
        related_name="created_leaves"
    )

    class Meta:
        db_table = "leave"

    def __str__(self):
        return f"{self.employee.first_name} {self.employee.family_name} ({self.start_date} - {self.end_date})"

class LeaveRequest(models.Model):

    class LeaveType(models.TextChoices):
        PAID = "paid_leave", "Paid leave"
        UNPAID = "unpaid_leave", "Unpaid leave"
        # SICK = "sick_leave", "Sick leave"

    class Period(models.TextChoices):
        AM = "am", "Morning"
        PM = "pm", "Afternoon"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"
    
    class RequestSource(models.TextChoices):
        DIGITAL = "digital", "Digital"
        PAPER = "paper", "Paper"

    id = models.CharField(
        primary_key=True,
        max_length=7,
        default=generate_short_id,
        editable=False
    )

    employee = models.ForeignKey(
        "employees.Employee",
        on_delete=models.PROTECT,
        related_name="leave_requests"
    )

    source = models.CharField(
        max_length=20,
        choices=RequestSource.choices,
        default=RequestSource.DIGITAL,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    requested_by = models.ForeignKey(
        "employees.Employee",
        on_delete=models.PROTECT,
        related_name="created_leave_requests"
    )

    leave_type = models.CharField(
        max_length=50,
        choices=LeaveType.choices
    )

    start_date = models.DateField(null=True, blank=True)
    start_period = models.CharField(max_length=2, choices=Period.choices, null=True, blank=True)

    end_date = models.DateField(null=True, blank=True,)
    end_period = models.CharField(max_length=2, choices=Period.choices, null=True, blank=True)

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )

    paper_document = models.FileField(
        upload_to="leave_requests/",
        null=True,
        blank=True
    )

    employee_comment = models.TextField(
        null=True,
        blank=True
    )

    class Meta:
        db_table = "leave_request"

    def __str__(self):
        return f"Request number: {self.id} - {self.employee.first_name} {self.employee.family_name} ({self.start_date} - {self.end_date})"


class LeaveRequestReview(models.Model):

    class Role(models.TextChoices):
        MANAGER = "manager", "Manager"
        HR = "hr", "HR"

    class Decision(models.TextChoices):
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"

    leave_request = models.ForeignKey(
        "LeaveRequest",
        on_delete=models.CASCADE,
        related_name="reviews"
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices
    )

    reviewer = models.ForeignKey(
        "employees.Employee",
        on_delete=models.PROTECT,
        related_name="leave_reviews"
    )

    decision = models.CharField(
        max_length=20,
        choices=Decision.choices
    )

    comment = models.TextField(null=True, blank=True)

    reviewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("leave_request", "role")
    
    def __str__(self):
        return f"Leave request number: {self.leave_request.id} - Reviewer: {self.reviewer.family_name} ({self.reviewer.status}) - {self.decision}"
