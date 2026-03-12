from rest_framework import viewsets
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import HRPolicy
from employees.models import Employee 
from contracts.models import EmploymentContract
from .serializers import HRPolicySerializer, LeaveRequestTemplateSerializer


class HRPolicyViewSet(viewsets.ModelViewSet):
    queryset = HRPolicy.objects.all()
    serializer_class = HRPolicySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        try:
            employee = Employee.objects.get(user=self.request.user)
        except Employee.DoesNotExist:
            return HRPolicy.objects.none()

        contract = (
            EmploymentContract.objects
            .filter(employee=employee)
            .select_related("company")
            .order_by("-start_date")
            .first()
        )
        if not contract:
            return HRPolicy.objects.none()

        return HRPolicy.objects.filter(company=contract.company)

    def partial_update(self, request, *args, **kwargs):
        if "HR" not in request.user.groups.values_list("name", flat=True):
            return Response({"detail": "Accès refusé"}, status=403)
        return super().partial_update(request, *args, **kwargs)

class LeaveRequestTemplateViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def list(self, request):
        user = request.user

        try:
            employee = request.user.employee
        except Employee.DoesNotExist:
            return Response(
                {"error": "No employee found for this user"},
                status=400
            )

        contract = (
            EmploymentContract.objects
            .filter(employee=employee)
            .select_related("company")
            .order_by("-start_date") 
            .first()
        )

        if not contract:
            return Response(
                {"error": "No employment contract found for this employee"},
                status=400
            )

        company = contract.company

        template = HRPolicy.objects.filter(
            company=company
        ).first()

        if not template:
            return Response(
                {"error": "No template found for this company"},
                status=404
            )

        serializer = LeaveRequestTemplateSerializer(
            template,
            context={"request": request}
        )

        return Response(serializer.data)