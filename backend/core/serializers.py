from rest_framework import serializers
from django.contrib.auth.models import User
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import (
    Company,
    Placement,
    Internship,
    Student,
    Application,
    AcademicCalendar,
    UserProfile,
    SEP,
    TrainingSession,
)


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = '__all__'


class PlacementSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)

    class Meta:
        model = Placement
        fields = '__all__'


class InternshipSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source="company.name", read_only=True)

    class Meta:
        model = Internship
        fields = '__all__'


class StudentSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Student
        fields = '__all__'


class ApplicationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.name", read_only=True)
    placement_role = serializers.CharField(source="placement.role", read_only=True)
    internship_role = serializers.CharField(source="internship.role", read_only=True)

    class Meta:
        model = Application
        fields = '__all__'

    def validate(self, attrs):
        student = attrs.get("student")
        placement = attrs.get("placement")
        internship = attrs.get("internship")

        if placement and internship:
            raise serializers.ValidationError("Choose either placement or internship.")
        if not placement and not internship:
            raise serializers.ValidationError("Placement or internship is required.")

        if placement and Application.objects.filter(student=student, placement=placement).exists():
            raise serializers.ValidationError({"detail": "Already applied for this placement."})

        if internship and Application.objects.filter(student=student, internship=internship).exists():
            raise serializers.ValidationError({"detail": "Already applied for this internship."})

        return attrs


class AcademicCalendarSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicCalendar
        fields = '__all__'


class SEPSerializer(serializers.ModelSerializer):
    class Meta:
        model = SEP
        fields = '__all__'

    def validate(self, attrs):
        start_date = attrs.get("start_date", getattr(self.instance, "start_date", None))
        end_date = attrs.get("end_date", getattr(self.instance, "end_date", None))
        time = attrs.get("time", getattr(self.instance, "time", None))
        venue = attrs.get("venue", getattr(self.instance, "venue", None))

        if start_date and end_date and TrainingSession.objects.filter(
            date__range=[start_date, end_date], time=time, venue=venue
        ).exists():
            raise serializers.ValidationError("Schedule conflict with a training session.")

        return attrs


class TrainingSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrainingSession
        fields = '__all__'

    def validate(self, attrs):
        date = attrs.get("date", getattr(self.instance, "date", None))
        time = attrs.get("time", getattr(self.instance, "time", None))
        venue = attrs.get("venue", getattr(self.instance, "venue", None))

        conflict_qs = SEP.objects.filter(
            start_date__lte=date,
            end_date__gte=date,
            time=time,
            venue=venue,
        )
        if conflict_qs.exists():
            raise serializers.ValidationError("Schedule conflict with an SEP event.")

        return attrs


class AutoScheduleSEPSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=150)
    description = serializers.CharField()
    start_date = serializers.DateField()
    time = serializers.TimeField()
    venue = serializers.CharField(max_length=120)
    num_classes = serializers.IntegerField(min_value=1, max_value=5)


class ApplySerializer(serializers.Serializer):
    pass


class UserSummarySerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    def get_role(self, obj):
        if obj.is_superuser or obj.is_staff:
            return UserProfile.ROLE_ADMIN
        profile = getattr(obj, "profile", None)
        return getattr(profile, "role", UserProfile.ROLE_STUDENT)

    class Meta:
        model = User
        fields = ("id", "username", "role")


class UserAdminSerializer(serializers.ModelSerializer):
    role = serializers.ChoiceField(choices=UserProfile.ROLE_CHOICES, write_only=True)
    password = serializers.CharField(write_only=True, min_length=6, required=False)
    role_display = serializers.SerializerMethodField()

    def get_role_display(self, obj):
        profile = getattr(obj, "profile", None)
        return getattr(profile, "role", UserProfile.ROLE_STUDENT)

    class Meta:
        model = User
        fields = ("id", "username", "password", "is_active", "is_staff", "role", "role_display")
        read_only_fields = ("is_staff",)

    def create(self, validated_data):
        role = validated_data.pop("role", UserProfile.ROLE_STUDENT)
        password = validated_data.pop("password", None)
        user = User(**validated_data)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.is_staff = role == UserProfile.ROLE_ADMIN
        user.save()

        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.role = role
        profile.save(update_fields=["role"])

        if role == UserProfile.ROLE_STUDENT:
            Student.objects.get_or_create(
                user=user,
                defaults={
                    "name": user.username,
                    "email": None,
                    "department": "Undeclared",
                    "year": 1,
                },
            )

        return user

    def update(self, instance, validated_data):
        role = validated_data.pop("role", None)
        password = validated_data.pop("password", None)

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if password:
            instance.set_password(password)

        if role:
            instance.is_staff = role == UserProfile.ROLE_ADMIN

        instance.save()

        if role:
            profile, _ = UserProfile.objects.get_or_create(user=instance)
            profile.role = role
            profile.save(update_fields=["role"])
            if role == UserProfile.ROLE_STUDENT:
                Student.objects.get_or_create(
                    user=instance,
                    defaults={
                        "name": instance.username,
                        "email": None,
                        "department": "Undeclared",
                        "year": 1,
                    },
                )

        return instance


class RegisterSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=6)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already exists.")
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
        )
        profile = user.profile
        profile.role = UserProfile.ROLE_STUDENT
        profile.save(update_fields=["role"])

        Student.objects.get_or_create(
            user=user,
            defaults={
                "name": user.username,
                "email": None,
                "department": "Undeclared",
                "year": 1,
            },
        )
        return user


class CreateAdminSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(write_only=True, min_length=6)

    def validate_username(self, value):
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already exists.")
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
            is_staff=True,
        )
        profile = user.profile
        profile.role = UserProfile.ROLE_ADMIN
        profile.save(update_fields=["role"])
        return user


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @staticmethod
    def _safe_role(user):
        if user.is_superuser or user.is_staff:
            return UserProfile.ROLE_ADMIN
        profile = getattr(user, "profile", None)
        return getattr(profile, "role", UserProfile.ROLE_STUDENT)

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["username"] = user.username
        token["role"] = cls._safe_role(user)
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = {
            "id": self.user.id,
            "username": self.user.username,
            "role": self._safe_role(self.user),
        }
        return data