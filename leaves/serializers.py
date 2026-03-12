from rest_framework import serializers

from leaves.services import calculate_leave_days
from .models import Leave, LeaveBalance, LeaveRequest, LeaveRequestReview
from employees.models import Employee


class EmployeeMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = ["id", "first_name", "family_name"]


class LeaveRequestReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = LeaveRequestReview
        fields = [
            "role",
            "decision",
            "reviewed_at",
            "comment",
            "reviewer",
        ]

class LeaveRequestSerializer(serializers.ModelSerializer):
    status_label = serializers.SerializerMethodField()
    employee = EmployeeMiniSerializer(read_only=True)
    employee_full_name = serializers.SerializerMethodField()
    reviews = LeaveRequestReviewSerializer(many=True, read_only=True)
    number_of_days = serializers.SerializerMethodField()

    class Meta:
        model = LeaveRequest
        fields = [
            "id",
            "employee",
            "employee_full_name",
            "leave_type",
            "start_date",
            "start_period",
            "end_date",
            "end_period",
            "employee_comment",
            "status",
            "status_label",
            "created_at",
            "source",
            "paper_document",
            "reviews",
            "number_of_days"
        ]
        read_only_fields = [
            "id",
            "status",
            "created_at",
        ]

    def get_status_label(self, obj):

        if obj.status == LeaveRequest.Status.REJECTED:
            return "Refusée"
        
        if obj.status == LeaveRequest.Status.APPROVED:
            return "Validée"
        
        if obj.status == LeaveRequest.Status.CANCELLED:
            return "Annulée"

        contract = None
        if (
            hasattr(obj.employee, "prefetched_contracts")
            and obj.employee.prefetched_contracts
        ):
            contract = obj.employee.prefetched_contracts[0]

        hr_policy = contract.company.hr_policy if contract else None

        if not hr_policy:
            return obj.get_status_display()

        requires_manager = hr_policy.requires_manager_approval
        requires_hr = hr_policy.requires_hr_approval

        manager_review = obj.reviews.filter(role="manager").first()
        hr_review = obj.reviews.filter(role="hr").first()

        manager_not_reviewed = manager_review is None
        hr_not_reviewed = hr_review is None

        if requires_manager and manager_not_reviewed:
            return "En attente de validation Manager"

        if requires_hr and hr_not_reviewed:
            if requires_manager and manager_review:
                return "Traitée par Manager. En attente de validation RH"

        return "En attente de validation RH"
        
    def get_employee_full_name(self, obj):
        return f"{obj.employee.first_name} {obj.employee.family_name}"
    
    def get_number_of_days(self, obj):

        contracts = getattr(obj.employee, "prefetched_contracts", [])
        contract = contracts[0] if contracts else None

        if not contract:
            return 0

        policy = contract.company.hr_policy

        return calculate_leave_days(
            obj.start_date,
            obj.end_date,
            obj.start_period,
            obj.end_period,
            mode=policy.acquisition_mode,
        )
    
    def validate(self, data):

        source = data.get("source")

        start_date = data.get("start_date")
        end_date = data.get("end_date")
        start_period = data.get("start_period")
        end_period = data.get("end_period")
        paper_document = data.get("paper_document")

        if source == LeaveRequest.RequestSource.PAPER:
            if not paper_document:
                raise serializers.ValidationError(
                    "A PDF document is required for paper requests"
                )

        if source == LeaveRequest.RequestSource.DIGITAL:
            if not start_date or not end_date:
                raise serializers.ValidationError(
                    "Les dates sont obligatoires pour une demande digitale."
                )
            if end_date and start_date and end_date < start_date:
                raise serializers.ValidationError(
                    "La date de fin ne peut pas être avant la date de début."
                )
            if start_date == end_date:
                if start_period == "pm" and end_period == "am":
                    raise serializers.ValidationError(
                        "Les périodes sont incohérentes."
                    )

        return data
    
class LeaveBalanceSerializer(serializers.ModelSerializer):
    remaining_days = serializers.ReadOnlyField()
    period_label = serializers.ReadOnlyField()

    class Meta:
        model = LeaveBalance
        fields = [
            "id",
            "leave_type",
            "period_key",
            "period_label",
            "acquisition_start",
            "acquisition_end",
            "acquired_days",
            "used_days",
            "remaining_days",
        ]


class LeaveSerializer(serializers.ModelSerializer):
    class Meta:
        model = Leave
        fields = [
            "id",
            "employee",
            "leave_type",
            "start_date",
            "start_period",
            "end_date",
            "end_period",
            "status",
            "created_at",
            "created_by",
        ]
        read_only_fields = ["id", "status", "created_at", "created_by"]


class LeavePlanningSerializer(serializers.ModelSerializer):
    employee_id = serializers.UUIDField(source="employee.id")
    first_name = serializers.CharField(source="employee.first_name")
    family_name = serializers.CharField(source="employee.family_name")

    class Meta:
        model = Leave
        fields = [
            "employee_id",
            "first_name",
            "family_name",
            "leave_type", 
            "start_date",
            "end_date",
        ]

class LeaveCreateSerializer(serializers.ModelSerializer):
    employee_id = serializers.PrimaryKeyRelatedField(
        source='employee',
        queryset=Employee.objects.all()
    )

    class Meta:
        model = Leave
        fields = [
            "id",
            "employee_id",
            "leave_type",
            "start_date",
            "start_period",
            "end_date",
            "end_period",
            "status",
        ]
        read_only_fields = ["status", "id", "first_name", "family_name", "created_by"]