from rest_framework.routers import DefaultRouter
from .views import LeaveBalanceViewSet, LeaveRequestViewSet, LeaveViewSet

router = DefaultRouter()
router.register(r'leave-request', LeaveRequestViewSet, basename="leave-request")
router.register(r"leave-balances", LeaveBalanceViewSet, basename="leave-balances")
router.register(r"leave", LeaveViewSet, basename="leave")

urlpatterns = router.urls