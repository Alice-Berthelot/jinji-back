from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db.models import Sum
from leaves.models import LeaveBalance, LeaveRequest
from companies.models import HRPolicy
from datetime import date, timedelta

class Command(BaseCommand):

    help = "Accrue monthly leave days according to HR policy, taking unpaid/sick leaves into account"

    def handle(self, *args, **kwargs):
        today = date.today()
        first_day_last_month = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
        last_day_last_month = today.replace(day=1) - timedelta(days=1)

        balances = LeaveBalance.objects.select_related(
            "employee__company__hr_policy",
            "employee"
        )

        for balance in balances:
            policy = balance.employee.company.hr_policy

            if policy.acquisition_mode == HRPolicy.AcquisitionMode.WORKING_DAYS:
                monthly = Decimal("2.5")
            else:
                monthly = Decimal("2.08")

            leave_deduction = LeaveRequest.objects.filter(
                employee=balance.employee,
                status=LeaveRequest.Status.APPROVED,
                leave_type__in=["unpaid_leave", "sick_leave"],
                start_date__gte=first_day_last_month,
                end_date__lte=last_day_last_month
            ).aggregate(total_days=Sum("number_of_days"))["total_days"] or 0

            balance.acquired_days += monthly - Decimal(leave_deduction)
            balance.save()

        self.stdout.write(
            self.style.SUCCESS("Leave balances updated with deductions for unpaid/sick leaves")
        )