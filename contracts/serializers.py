from rest_framework import serializers
from .models import EmploymentContract, ExternalContract

class EmploymentContractSerializer(serializers.ModelSerializer):
    position_label = serializers.CharField(source="position.label", read_only=True)
    company_name = serializers.CharField(source="company.name", read_only=True)

    class Meta:
        model = EmploymentContract
        fields = [
            "id",
            "contract_type",
            "start_date",
            "end_date",
            "ground",
            "company_name",
            "position_label",
        ]


class ExternalContractSerializer(serializers.ModelSerializer):
    client_company_name = serializers.CharField(source="client_company.name", read_only=True)

    class Meta:
        model = ExternalContract
        fields = [
            "id",
            "label",
            "start_date",
            "end_date",
            "employer_company",
            "client_company_name",
        ]