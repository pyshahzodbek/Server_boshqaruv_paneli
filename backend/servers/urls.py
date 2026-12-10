from rest_framework.routers import DefaultRouter

from .views import ServerGroupViewSet, ServerViewSet

router = DefaultRouter()
router.register("servers", ServerViewSet, basename="server")
router.register("groups", ServerGroupViewSet, basename="group")

urlpatterns = router.urls
