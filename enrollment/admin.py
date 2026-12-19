from django.contrib import admin
from django import forms
from django.core.exceptions import ValidationError
from .models import Course, Department, Enrollment, Student

admin.site.site_header = "EnrollHub Administration"
admin.site.site_title = "EnrollHub"
admin.site.index_title = "Manage academic records"

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ("roll_number", "full_name", "department", "user")
    list_filter = ("department",)
    search_fields = ("roll_number", "user__first_name", "user__username")
    list_select_related = ("user", "department")

class CourseAdminForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = "__all__"

    def clean_capacity(self):
        capacity = self.cleaned_data["capacity"]
        if self.instance.pk:
            # Admin change forms run in a transaction. Lock the course before
            # checking membership, just as the enrollment service does.
            course = Course.objects.select_for_update().get(pk=self.instance.pk)
            if capacity < course.enrollments.count():
                raise ValidationError("Capacity cannot be less than current enrollment.")
        return capacity

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    form = CourseAdminForm
    list_display = ("code", "name", "department", "instructor", "capacity", "total_enrolled")
    list_filter = ("department",)
    search_fields = ("code", "name", "instructor")
    list_select_related = ("department",)

    def get_queryset(self, request):
        from django.db.models import Count
        return super().get_queryset(request).annotate(num_enrolled=Count("enrollments"))

    @admin.display(description="Enrolled", ordering="num_enrolled")
    def total_enrolled(self, obj):
        return obj.num_enrolled

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("student", "course", "enrolled_at")
    list_filter = ("course__department", "course")
    search_fields = ("student__roll_number", "course__name")
    list_select_related = ("student__user", "course")
    readonly_fields = ("student", "course", "enrolled_at")

    # Avoid a back door around duplicate and capacity checks.
    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False
