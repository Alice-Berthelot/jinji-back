from django.forms import ValidationError
from employees.models import Employee
from leaves.services import calculate_leave_days, deduct_leave, get_leave_request_days
from .models import LeaveBalance, LeaveRequest, LeaveRequestReview, Leave
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import LeaveRequestReview
from employees.models import Employee
from .models import LeaveRequest
from .serializers import LeaveBalanceSerializer, LeaveCreateSerializer, LeavePlanningSerializer, LeaveRequestSerializer, LeaveSerializer
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from django.db.models import Prefetch
from contracts.models import EmploymentContract
from rules.models import HRPolicy
from rest_framework.decorators import action
from rest_framework.response import Response
from django.utils import timezone
from rest_framework import status
from notifications.services import notify_user
from django.http import FileResponse
from django.db import transaction

from leaves import serializers


class LeaveBalanceViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = LeaveBalanceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        employee = Employee.objects.get(user=self.request.user)

        return LeaveBalance.objects.filter(
            employee=employee
        ).order_by("-acquisition_start")

    @action(detail=False, methods=["get"])
    def me(self, request):
        queryset = self.get_queryset()

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=["get"])
    def employee(self, request):
        employee_id = request.query_params.get("employee_id")

        if not employee_id:
            return Response(
                {"detail": "employee_id requis"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            target_employee = Employee.objects.get(id=employee_id)
        except Employee.DoesNotExist:
            return Response(
                {"detail": "Employé non trouvé"},
                status=status.HTTP_404_NOT_FOUND
            )

        balances = LeaveBalance.objects.filter(
            employee=target_employee
        ).order_by("-acquisition_start")

        serializer = self.get_serializer(balances, many=True)
        return Response(serializer.data)
    

class LeaveRequestViewSet(viewsets.ModelViewSet):
    serializer_class = LeaveRequestSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.get_base_queryset()

    def get_base_queryset(self):
        last_contract = EmploymentContract.objects.order_by("-start_date")

        return (
            LeaveRequest.objects
            .select_related("employee")
            .prefetch_related(
                Prefetch(
                    "employee__contracts",
                    queryset=last_contract,
                    to_attr="prefetched_contracts",
                ),
            "reviews",
            )
            .order_by("-created_at")
        )

    @action(detail=False, methods=["get"])
    def employee(self, request):
        requester_employee = Employee.objects.get(user=request.user)

        queryset = self.get_base_queryset().filter(
            requested_by=requester_employee
        )
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def manager(self, request):
        employee = Employee.objects.get(user=request.user)
        queryset = self.get_base_queryset().filter(
            employee__employeeteam__team__manager=employee
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"])
    def hr(self, request):
        requester_employee = Employee.objects.get(user=request.user)
        queryset = self.get_base_queryset().exclude(
            requested_by=requester_employee
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    def perform_create(self, serializer):
        employee = Employee.objects.get(user=self.request.user)
        leave_request = serializer.save(
            requested_by=employee,
            employee=employee,
            status=LeaveRequest.Status.PENDING,
        )

        employee_team = leave_request.employee.employeeteam_set.first()

        print("employee_team:", employee_team)

        if employee_team:
            print("team:", employee_team.team)
            print("manager:", employee_team.team.manager)
            print("manager user:", getattr(employee_team.team.manager, "user", None))
            
        manager = leave_request.employee.employeeteam_set.first().team.manager
        if manager and manager.user:
            notify_user(
                manager.user,
                f"Nouvelle demande de congé à valider pour {leave_request.employee.first_name} {leave_request.employee.family_name}."
            )

    def finalize_leave_if_fully_approved(self, leave_request, hr_policy):
        manager_review = LeaveRequestReview.objects.filter(
            leave_request=leave_request,
            role=LeaveRequestReview.Role.MANAGER,
            decision=LeaveRequestReview.Decision.APPROVED,
        ).exists()

        hr_review = LeaveRequestReview.objects.filter(
            leave_request=leave_request,
            role=LeaveRequestReview.Role.HR,
            decision=LeaveRequestReview.Decision.APPROVED,
        ).exists()

        manager_required = hr_policy.requires_manager_approval
        hr_required = hr_policy.requires_hr_approval

        approved = False

        if manager_required and hr_required:
            approved = manager_review and hr_review
        elif manager_required:
            approved = manager_review
        elif hr_required:
            approved = hr_review

        if not approved:
            return
        
        if leave_request.start_date is None or leave_request.end_date is None:
            raise ValidationError("Start and end dates are required to create a leave.")
        
        if leave_request.start_period is None or leave_request.end_period is None:
            raise ValidationError("Start period or end period is missing.")

        if leave_request.leave_type == LeaveRequest.LeaveType.PAID:

            days = get_leave_request_days(leave_request)

            try:
                deduct_leave(
                    employee=leave_request.employee,
                    days=days,
                    leave_type="paid_leave"
                )
            except ValueError:
                raise ValidationError("Solde insuffisant")

        leave_request.status = LeaveRequest.Status.APPROVED
        leave_request.save()

        notify_user(
            leave_request.employee.user,
            f"Votre demande a été totalement approuvée."
        )

        Leave.objects.create(
            employee=leave_request.employee,
            leave_type=leave_request.leave_type,
            start_date=leave_request.start_date,
            start_period=leave_request.start_period or Leave.Period.AM,
            end_date=leave_request.end_date,
            end_period=leave_request.end_period or Leave.Period.PM,
            status=Leave.Status.ACTIVE,
            created_by=leave_request.requested_by,
        )

    @action(detail=True, methods=["post"])
    def approve_manager(self, request, pk=None):
        leave_request = self.get_object()

        if leave_request.status != LeaveRequest.Status.PENDING:
            return Response(
                {"detail": "Cette demande ne peut plus être modifiée."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        manager_employee = Employee.objects.get(user=request.user)

        review, created = LeaveRequestReview.objects.get_or_create(
            leave_request=leave_request,
            role=LeaveRequestReview.Role.MANAGER,
            defaults={
                "reviewer": manager_employee,
                "decision": LeaveRequestReview.Decision.APPROVED,
                "comment": request.data.get("comment", ""),
                "reviewed_at": timezone.now(),
            }
        )

        review.decision = "approved"
        review.reviewer = manager_employee
        review.reviewed_at = timezone.now()
        review.comment = request.data.get("comment", "")
        review.save()

        notify_user(
            leave_request.employee.user,
            f"Votre demande d'absence a été approuvée par {manager_employee.first_name} {manager_employee.family_name}."
        )
        
        serializer = self.get_serializer(leave_request)
        return Response(serializer.data, status=status.HTTP_200_OK)


    @action(detail=True, methods=["post"])
    def approve_hr(self, request, pk=None):
        with transaction.atomic():
            leave_request = self.get_object()

            hr_employee = Employee.objects.get(user=request.user)

            contracts = getattr(leave_request.employee, "prefetched_contracts", [])
            contract = contracts[0] if contracts else None

            if not contract:
                return Response({"detail": "No contract found"}, status=400)

            hr_policy = HRPolicy.objects.filter(company=contract.company).first()

            if not hr_policy or not hr_policy.requires_hr_approval:
                return Response(
                    {"detail": "Cette demande ne nécessite pas de validation RH."},
                    status=400,
                )

            manager_review = LeaveRequestReview.objects.filter(
                leave_request=leave_request,
                role=LeaveRequestReview.Role.MANAGER,
                decision=LeaveRequestReview.Decision.APPROVED,
            ).exists()

            if hr_policy.requires_manager_approval and not manager_review:
                return Response(
                    {"detail": "Le manager doit valider la demande avant le RH."},
                    status=400,
                )

            review, created = LeaveRequestReview.objects.get_or_create(
                leave_request=leave_request,
                role=LeaveRequestReview.Role.HR,
                defaults={
                    "reviewer": hr_employee,
                    "decision": LeaveRequestReview.Decision.APPROVED,
                    "reviewed_at": timezone.now(),
                    "comment": request.data.get("comment", ""),
                },
            )

            if not created:
                return Response(
                    {"detail": "Le RH a déjà validé cette demande."},
                    status=400,
                )

            self.finalize_leave_if_fully_approved(leave_request, hr_policy)

            serializer = self.get_serializer(leave_request)
            return Response(serializer.data)
    
    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        leave_request = self.get_object()
     
        cancellation_requester_employee = Employee.objects.get(user=request.user)

        if leave_request.requested_by != cancellation_requester_employee:
            return Response(
                {"detail": "Vous n'êtes pas autorisé à annuler cette demande."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if leave_request.status != LeaveRequest.Status.PENDING:
            return Response(
                {"detail": "Cette demande ne peut plus être annulée."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        leave_request.status = LeaveRequest.Status.CANCELLED
        leave_request.save()

        notify_user(
            leave_request.employee.user,
            f"Votre demande du {leave_request.start_date} au {leave_request.end_date} a été annulée."
        )

        return Response(
            {"detail": "Demande annulée avec succès."},
            status=status.HTTP_200_OK,
        )

    def get_hr_policy(self, leave_request):
        contracts = getattr(leave_request.employee, "prefetched_contracts", [])
        contract = contracts[0] if contracts else None

        if not contract:
            return None

        return HRPolicy.objects.filter(company=contract.company).first()
    
    @action(detail=True, methods=["post"])
    def reject_manager(self, request, pk=None):
        leave_request = self.get_object()

        if leave_request.status != LeaveRequest.Status.PENDING:
            return Response(
                {"detail": "Cette demande ne peut plus être modifiée."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        manager_employee = Employee.objects.get(user=request.user)

        review, _ = LeaveRequestReview.objects.update_or_create(
            leave_request=leave_request,
            role=LeaveRequestReview.Role.MANAGER,
            defaults={
                "reviewer": manager_employee,
                "decision": LeaveRequestReview.Decision.REJECTED,
                "comment": request.data.get("comment", ""),
                "reviewed_at": timezone.now(),
            },
        )

        hr_policy = self.get_hr_policy(leave_request)

        if hr_policy and not hr_policy.requires_hr_approval:
            leave_request.status = LeaveRequest.Status.CANCELLED
            leave_request.save()

        notify_user(
            leave_request.employee.user,
            f"Votre demande a été refusée par {manager_employee.first_name} {manager_employee.family_name}."
        )

        return Response(
            {"detail": "Décision enregistrée."},
            status=status.HTTP_200_OK,
        )
    
    @action(detail=True, methods=["post"])
    def reject_hr(self, request, pk=None):
        leave_request = self.get_object()

        if leave_request.status != LeaveRequest.Status.PENDING:
            return Response(
                {"detail": "Cette demande ne peut plus être modifiée."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        hr_employee = Employee.objects.get(user=request.user)

        review, _ = LeaveRequestReview.objects.update_or_create(
            leave_request=leave_request,
            role=LeaveRequestReview.Role.HR,
            defaults={
                "reviewer": hr_employee,
                "decision": LeaveRequestReview.Decision.REJECTED,
                "comment": request.data.get("comment", ""),
                "reviewed_at": timezone.now(),
            },
        )

        leave_request.status = LeaveRequest.Status.REJECTED
        leave_request.save()

        notify_user(
            leave_request.employee.user,
            f"Votre demande a été refusée par {hr_employee.first_name} {hr_employee.family_name}."
        )

        return Response(
            {"detail": "Demande refusée par le RH."},
            status=status.HTTP_200_OK,
        )
    
    @action(detail=True, methods=["get"], url_path="download-paper")
    def download_paper(self, request, pk=None):

        try:
            leave_request = self.get_object()
        except LeaveRequest.DoesNotExist:
            return Response({"detail": "Demande non trouvée"}, status=status.HTTP_404_NOT_FOUND)

        if leave_request.source != LeaveRequest.RequestSource.PAPER:
            return Response(
                {"detail": "Cette demande n'a pas de version papier."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not leave_request.paper_document:
            return Response(
                {"detail": "Aucun fichier PDF disponible."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return FileResponse(
            leave_request.paper_document.open(),
            as_attachment=True,
            filename=f"demande_absence_{leave_request.employee.first_name}_{leave_request.employee.family_name}.pdf"
        )
    
    @action(detail=True, methods=["patch"], url_path="fill-paper")
    def fill_paper(self, request, pk=None):

        leave_request = self.get_object()

        if leave_request.source != LeaveRequest.RequestSource.PAPER:
            return Response(
                {"detail": "Cette action est réservée aux demandes papier."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(
            leave_request,
            data=request.data,
            partial=True
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

class LeaveViewSet(viewsets.ModelViewSet):
    queryset = Leave.objects.all()
    serializer_class = LeavePlanningSerializer
    permission_classes = [IsAuthenticated]

    def get_planning_queryset(self):
        employee = Employee.objects.get(user=self.request.user)

        base_queryset = Leave.objects.filter(
            status=Leave.Status.ACTIVE
        ).select_related("employee")

        if self.request.user.groups.filter(name="HR").exists():
            return base_queryset

        if self.request.user.groups.filter(name="MANAGER").exists():
            return base_queryset.filter(
                employee__employeeteam__team__manager=employee
            )

        return base_queryset.filter(employee=employee)

    @action(detail=False, methods=["get"])
    def planning(self, request):
        leaves = self.get_planning_queryset()
        serializer = LeavePlanningSerializer(leaves, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="employee/(?P<employee_id>[^/.]+)")
    def planning_employee(self, request, employee_id=None):
        leaves = self.get_planning_queryset().filter(employee_id=employee_id)
        serializer = LeavePlanningSerializer(leaves, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=["get"], url_path="me")
    def me(self, request):

        employee = Employee.objects.get(user=request.user)

        leaves = Leave.objects.filter(
            employee=employee,
            status=Leave.Status.ACTIVE
        )

        serializer = LeavePlanningSerializer(leaves, many=True)

        return Response(serializer.data)

    @action(detail=False, methods=["post"], url_path="perform_create")
    def perform_create(self, request):
        serializer = LeaveCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        employee = Employee.objects.get(id=request.data.get("employee_id"))
        requester_employee = Employee.objects.get(user=request.user)

        leave = serializer.save(
            employee=employee,
            created_by=requester_employee
        )

        if leave.leave_type == Leave.LeaveType.PAID:
            days = calculate_leave_days(
                start_date=leave.start_date,
                end_date=leave.end_date,
                start_period=leave.start_period,
                end_period=leave.end_period,
                mode="working_days",
            )
            try:
                deduct_leave(employee=leave.employee, days=days, leave_type="paid_leave")
            except ValueError:
                raise ValidationError("Solde insuffisant")

        notify_user(leave.employee.user, f"Une absence a été créée pour votre compte, du {leave.start_date} au {leave.end_date}")

        return Response(LeavePlanningSerializer(leave).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        leave = self.get_object()

        requester_employee = Employee.objects.get(user=request.user)

        is_employee = leave.employee == requester_employee
        is_hr = request.user.groups.filter(name="HR").exists()

        if not (is_employee or is_hr):
            return Response(
                {"detail": "Vous n'êtes pas autorisé à annuler cette absence."},
                status=status.HTTP_403_FORBIDDEN
            )

        if leave.status == Leave.Status.CANCELLED:
            return Response(
                {"detail": "Cette absence est déjà annulée."},
                status=status.HTTP_400_BAD_REQUEST
            )

        leave.status = Leave.Status.CANCELLED
        leave.save()

        notify_user(
            leave.employee.user,
            f"Votre absence du {leave.start_date} au {leave.end_date} a été annulée."
        )

        return Response(
            {"detail": "Absence annulée avec succès."},
            status=status.HTTP_200_OK
        )
