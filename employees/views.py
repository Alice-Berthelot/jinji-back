from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from .models import Employee
from .serializers import EmployeeNameSerializer, EmployeeSerializer
from .permissions import IsHROrManager
from rest_framework.response import Response
from rest_framework import status


class EmployeeViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated, IsHROrManager]

    def get_queryset(self):
        user = self.request.user

        if user.groups.filter(name="HR").exists():
            return Employee.objects.select_related("user").all()
        
        if user.groups.filter(name="MANAGER").exists():
            manager_employee = Employee.objects.get(user=user)

            return (
                Employee.objects
                .filter(
                    employeeteam__team__manager=manager_employee
                )
                .select_related("user")
                .distinct()
            )

        return Employee.objects.none()
    
    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def me(self, request):
        try:
            employee = Employee.objects.only(
                "id", "first_name", "family_name"
            ).get(user=request.user)

            return Response({
                "id": employee.id,
                "first_name": employee.first_name,
                "full_name": employee.full_name
            })

        except Employee.DoesNotExist:
            return Response(
                {"detail": "User is not an employee"},
                status=status.HTTP_404_NOT_FOUND
            )

    def retrieve(self, request, pk=None):
        user = request.user
        try:
            employee = Employee.objects.select_related("user").get(pk=pk)
        except Employee.DoesNotExist:
            return Response({"detail": "Employee not found"}, status=status.HTTP_404_NOT_FOUND)

        if user.groups.filter(name="HR").exists():
            serializer = EmployeeSerializer(employee)
            return Response(serializer.data)

        if user.groups.filter(name="MANAGER").exists():
            manager_employee = Employee.objects.get(user=user)
            if employee.employeeteam_set.filter(team__manager=manager_employee).exists():
                serializer = EmployeeSerializer(employee)
                return Response(serializer.data)
            return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)

        return Response({"detail": "Forbidden"}, status=status.HTTP_403_FORBIDDEN)
    
    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def my_profile(self, request):
        employee = Employee.objects.select_related("user").get(user=request.user)
        serializer = EmployeeSerializer(employee)
        return Response(serializer.data)