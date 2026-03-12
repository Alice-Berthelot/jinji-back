from rest_framework.routers import DefaultRouter
from .views import HRPolicyViewSet, LeaveRequestTemplateViewSet

router = DefaultRouter()
router.register(r"hr-policies", HRPolicyViewSet, basename="hr-policy")
router.register(r"leave-request-template", LeaveRequestTemplateViewSet, basename="leave-request-template")

urlpatterns = router.urls