from datetime import timedelta
from django.contrib.auth.models import User
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from .models import Company, Placement, Internship, Student, Application, AcademicCalendar, SEP, TrainingSession
from .permissions import IsAdminOrReadOnly, IsAdminOrReadOwnApplications, IsAdminRole, is_admin_user
from .serializers import (
    CompanySerializer,
    PlacementSerializer,
    InternshipSerializer,
    StudentSerializer,
    ApplicationSerializer,
    AcademicCalendarSerializer,
    ApplySerializer,
    RegisterSerializer,
    CreateAdminSerializer,
    CustomTokenObtainPairSerializer,
    UserSummarySerializer,
    UserAdminSerializer,
    SEPSerializer,
    TrainingSessionSerializer,
    AutoScheduleSEPSerializer,
)


class LoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


class RegisterView(GenericAPIView):
    permission_classes = [permissions.AllowAny]
    serializer_class = RegisterSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSummarySerializer(user).data, status=status.HTTP_201_CREATED)


class CurrentUserView(GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        return Response(UserSummarySerializer(request.user).data)


class CreateAdminView(GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = CreateAdminSerializer

    def post(self, request):
        if not is_admin_user(request.user):
            return Response({"detail": "Only admins can create admins."}, status=status.HTTP_403_FORBIDDEN)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        admin_user = serializer.save()
        return Response(UserSummarySerializer(admin_user).data, status=status.HTTP_201_CREATED)


class UserManagementViewSet(viewsets.ModelViewSet):
    queryset = User.objects.select_related("profile").all().order_by("username")
    serializer_class = UserAdminSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminRole]


class ScheduleEventsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        seps = SEP.objects.all()
        trainings = TrainingSession.objects.all()
        return Response(
            {
                "sep_events": SEPSerializer(seps, many=True).data,
                "training_sessions": TrainingSessionSerializer(trainings, many=True).data,
            }
        )


class CompanyViewSet(viewsets.ModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanySerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]


class PlacementViewSet(viewsets.ModelViewSet):
    queryset = Placement.objects.select_related("company").all()
    serializer_class = PlacementSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]

    def get_permissions(self):
        if self.action == "apply":
            return [permissions.IsAuthenticated()]
        return [permission() for permission in self.permission_classes]

    @action(detail=True, methods=["post"])
    def apply(self, request, pk=None):
        serializer = ApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if is_admin_user(request.user):
            return Response({"detail": "Admins cannot apply."}, status=status.HTTP_403_FORBIDDEN)

        student = Student.objects.filter(user=request.user).first()
        if not student:
            return Response({"detail": "Student not found."}, status=status.HTTP_404_NOT_FOUND)

        placement = self.get_object()

        if Application.objects.filter(student=student, placement=placement).exists():
            return Response({"detail": "Already Applied"}, status=status.HTTP_400_BAD_REQUEST)

        conflict = Application.is_conflict(placement.deadline)
        application = Application.objects.create(student=student, placement=placement)

        payload = {
            "detail": "Application submitted successfully",
            "application_id": application.id,
            "has_conflict": conflict,
        }
        if conflict:
            events = AcademicCalendar.objects.filter(date=placement.deadline).values_list("event_name", flat=True)
            payload["conflict_events"] = list(events)

        return Response(payload, status=status.HTTP_201_CREATED)


class InternshipViewSet(viewsets.ModelViewSet):
    queryset = Internship.objects.select_related("company").all()
    serializer_class = InternshipSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]

    def get_permissions(self):
        if self.action == "apply":
            return [permissions.IsAuthenticated()]
        return [permission() for permission in self.permission_classes]

    @action(detail=True, methods=["post"])
    def apply(self, request, pk=None):
        serializer = ApplySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if is_admin_user(request.user):
            return Response({"detail": "Admins cannot apply."}, status=status.HTTP_403_FORBIDDEN)

        student = Student.objects.filter(user=request.user).first()
        if not student:
            return Response({"detail": "Student not found."}, status=status.HTTP_404_NOT_FOUND)

        internship = self.get_object()

        if Application.objects.filter(student=student, internship=internship).exists():
            return Response({"detail": "Already Applied"}, status=status.HTTP_400_BAD_REQUEST)

        application = Application.objects.create(student=student, internship=internship)
        return Response(
            {"detail": "Application submitted successfully", "application_id": application.id},
            status=status.HTTP_201_CREATED,
        )


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]

    def get_queryset(self):
        if is_admin_user(self.request.user):
            return Student.objects.all()
        return Student.objects.filter(user=self.request.user)


class ApplicationViewSet(viewsets.ModelViewSet):
    queryset = Application.objects.select_related("student", "placement", "internship").all()
    serializer_class = ApplicationSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOwnApplications]

    def get_queryset(self):
        if is_admin_user(self.request.user):
            return self.queryset
        return self.queryset.filter(student__user=self.request.user)


class AcademicCalendarViewSet(viewsets.ModelViewSet):
    queryset = AcademicCalendar.objects.all().order_by("date")
    serializer_class = AcademicCalendarSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]


class SEPViewSet(viewsets.ModelViewSet):
    queryset = SEP.objects.all().order_by("start_date", "time")
    serializer_class = SEPSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]

    @action(detail=False, methods=["post"])
    def auto_schedule(self, request):
        """Auto-schedule SEP events for multiple classes with 7 consecutive working days each."""
        if not is_admin_user(request.user):
            return Response({"detail": "Only admins can auto-schedule."}, status=status.HTTP_403_FORBIDDEN)

        serializer = AutoScheduleSEPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data
        title = data["title"]
        description = data["description"]
        start_date = data["start_date"]
        time = data["time"]
        venue = data["venue"]
        num_classes = data["num_classes"]

        try:
            created_events = []

            def next_working_day(day):
                while day.weekday() >= 5:
                    day += timedelta(days=1)
                return day

            def get_end_of_working_day_span(day, total_working_days):
                working_days_count = 1
                current_day = day
                while working_days_count < total_working_days:
                    current_day += timedelta(days=1)
                    if current_day.weekday() < 5:
                        working_days_count += 1
                return current_day

            next_class_start = next_working_day(start_date)

            for class_num in range(1, num_classes + 1):
                class_start_date = next_class_start
                class_end_date = get_end_of_working_day_span(class_start_date, total_working_days=7)

                sep_event = SEP.objects.create(
                    title=title,
                    description=description,
                    start_date=class_start_date,
                    end_date=class_end_date,
                    time=time,
                    venue=venue,
                    class_number=class_num,
                )
                created_events.append(SEPSerializer(sep_event).data)

                next_class_start = next_working_day(class_end_date + timedelta(days=1))

            return Response(
                {
                    "detail": f"Successfully scheduled SEP for {num_classes} classes (7 working days each).",
                    "total_events": len(created_events),
                    "events": created_events,
                },
                status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            return Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class TrainingSessionViewSet(viewsets.ModelViewSet):
    queryset = TrainingSession.objects.all().order_by("date", "time")
    serializer_class = TrainingSessionSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdminOrReadOnly]