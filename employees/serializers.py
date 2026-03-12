from rest_framework import serializers

from contracts.serializers import EmploymentContractSerializer, ExternalContractSerializer
from .models import Employee


class EmployeeSerializer(serializers.ModelSerializer):
    user_email = serializers.EmailField(source="user.email", read_only=True)
    full_name = serializers.CharField(read_only=True)
    contract = serializers.SerializerMethodField()
    team_name = serializers.SerializerMethodField()
    manager_name = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = [
            "id",
            "family_name",
            "first_name",
            "full_name",
            "seniority_date",
            "status",
            "user_email",
            "contract",
            "team_name",
            "manager_name"
        ]

    def get_contract(self, obj):
        if obj.status == "internal":
            latest_contract = obj.contracts.order_by("-start_date").first()
            if latest_contract:
                data = EmploymentContractSerializer(latest_contract).data
                data["type"] = "internal"
                return data
        elif obj.status == "external":
            latest_contract = obj.external_contracts.order_by("-start_date").first()
            if latest_contract:
                data = ExternalContractSerializer(latest_contract).data
                data["type"] = "external"
            return data
        return None
    
    def get_team_name(self, obj):
        employee_team = obj.employeeteam_set.select_related("team").first()
        if employee_team and employee_team.team:
            return employee_team.team.name
        return None

    def get_manager_name(self, obj):
        employee_team = (
            obj.employeeteam_set
            .select_related("team__manager")
            .first()
        )

        if employee_team and employee_team.team and employee_team.team.manager:
            return employee_team.team.manager.full_name

        return None

class EmployeeNameSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = Employee
        fields = ["id", "full_name"]