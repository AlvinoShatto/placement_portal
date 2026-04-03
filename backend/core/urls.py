from rest_framework.routers import DefaultRouter
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import *

router = DefaultRouter()
router.register('companies', CompanyViewSet)
router.register('placements', PlacementViewSet)
router.register('internships', InternshipViewSet)
router.register('students', StudentViewSet)
router.register('applications', ApplicationViewSet)
router.register('events', AcademicCalendarViewSet)
router.register('seps', SEPViewSet)
router.register('trainings', TrainingSessionViewSet)
router.register('users', UserManagementViewSet, basename='users')

urlpatterns = [
	path('auth/register/', RegisterView.as_view(), name='register'),
	path('auth/login/', LoginView.as_view(), name='login'),
	path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
	path('auth/me/', CurrentUserView.as_view(), name='current_user'),
	path('auth/create-admin/', CreateAdminView.as_view(), name='create_admin'),
	path('schedule/events/', ScheduleEventsView.as_view(), name='schedule_events'),
] + router.urls