from rest_framework.routers import DefaultRouter
from .views import UserPreferenceViewSet

router = DefaultRouter()
router.register(r"user-preferences", UserPreferenceViewSet, basename="user-preferences")

urlpatterns = router.urls