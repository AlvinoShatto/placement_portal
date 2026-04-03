from django.contrib import admin
from .models import Application, AcademicCalendar, Company, Internship, Placement, SEP, Student, TrainingSession, UserProfile


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
	list_display = ("id", "name", "email", "department", "year")
	search_fields = ("name", "email", "department")
	list_filter = ("department", "year")


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
	list_display = ("id", "name", "location")
	search_fields = ("name", "location")


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
	list_display = ("id", "company", "role", "lpa", "deadline")
	search_fields = ("role", "company__name", "skills_required")
	list_filter = ("company", "deadline")


@admin.register(Internship)
class InternshipAdmin(admin.ModelAdmin):
	list_display = ("id", "company", "role", "stipend", "duration")
	search_fields = ("role", "company__name", "skills_required")
	list_filter = ("company", "duration")


@admin.register(AcademicCalendar)
class AcademicCalendarAdmin(admin.ModelAdmin):
	list_display = ("id", "event_name", "event_type", "date")
	search_fields = ("event_name", "event_type")
	list_filter = ("event_type", "date")


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
	list_display = ("id", "student", "placement", "internship", "status")
	search_fields = (
		"student__name",
		"student__email",
		"placement__role",
		"internship__role",
	)
	list_filter = ("status",)


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
	list_display = ("id", "user", "role")
	search_fields = ("user__username", "role")
	list_filter = ("role",)


@admin.register(SEP)
class SEPAdmin(admin.ModelAdmin):
	list_display = ("id", "title", "class_number", "start_date", "end_date", "time", "venue")
	search_fields = ("title", "venue")
	list_filter = ("start_date", "class_number", "venue")


@admin.register(TrainingSession)
class TrainingSessionAdmin(admin.ModelAdmin):
	list_display = ("id", "title", "trainer", "date", "time", "venue")
	search_fields = ("title", "trainer", "venue")
	list_filter = ("date", "trainer", "venue")