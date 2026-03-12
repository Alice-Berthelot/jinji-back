from decimal import Decimal
from datetime import timedelta
from workalendar.europe import France
from leaves.models import LeaveBalance, LeaveRequest


def get_or_create_current_balance(employee, leave_type):

    policy = employee.company.hr_policy

    period_start = policy.acquisition_period_start
    period_end = policy.acquisition_period_end

    effective_start = max(period_start, employee.seniority_date)

    period_key = f"{period_start.year}-{period_end.year}"

    balance, _ = LeaveBalance.objects.get_or_create(
        employee=employee,
        leave_type=leave_type,
        period_key=period_key,
        defaults={
            "acquisition_start": effective_start,
            "acquisition_end": period_end,
            "acquired_days": 0,
            "used_days": 0,
        }
    )

    return balance

def deduct_leave(employee, days, leave_type="paid_leave"):

    balances = (
        LeaveBalance.objects
        .filter(employee=employee, leave_type=leave_type)
        .order_by("acquisition_start")
    )

    if not balances.exists():
        raise ValueError("No LeaveBalance found for this employee and leave type.")

    remaining_to_deduct = Decimal(days)

    # add a step to check if an HR policy authorizes postponing paid leave

    for balance in balances:

        available = balance.remaining_days

        if available <= 0:
            continue

        if available >= remaining_to_deduct:
            balance.used_days += remaining_to_deduct
            balance.save()
            return

        else:
            balance.used_days += available
            balance.save()
            remaining_to_deduct -= available

    if remaining_to_deduct > 0:
        raise ValueError("Insufficient leave balance")

def calculate_leave_days(
    start_date,
    end_date,
    start_period,
    end_period,
    mode="working_days", 
):

    if not start_date or not end_date:
        return Decimal("0")

    calendar = France()

    total_days = Decimal("0")
    current_date = start_date

    while current_date <= end_date:

        is_weekend = current_date.weekday() >= 5
        is_holiday = calendar.is_holiday(current_date)

        if mode == "working_days":
            if not is_weekend:
                total_days += Decimal("1")

        elif mode == "business_days":
            if not is_weekend and not is_holiday:
                total_days += Decimal("1")

        current_date += timedelta(days=1)

    if start_date == end_date:
        if start_period != end_period:
            total_days = Decimal("0.5")

    else:
        if start_period == "pm":
            total_days -= Decimal("0.5")

        if end_period == "am":
            total_days -= Decimal("0.5")

    if total_days < 0:
        total_days = Decimal("0")

    return total_days

def get_leave_request_days(leave_request: LeaveRequest) -> float:

    contracts = getattr(leave_request.employee, "prefetched_contracts", [])
    contract = contracts[0] if contracts else None

    if not contract:
        return 0

    policy = contract.company.hr_policy

    return calculate_leave_days(
        start_date=leave_request.start_date,
        end_date=leave_request.end_date,
        start_period=leave_request.start_period,
        end_period=leave_request.end_period,
        mode=policy.acquisition_mode,
    )