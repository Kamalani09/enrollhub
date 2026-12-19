from rest_framework import serializers
from .models import Course, Department, Student, Enrollment

class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ("id", "code", "name")

class StudentSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="full_name", read_only=True)
    department_name = serializers.CharField(source="department.name", read_only=True)
    class Meta:
        model = Student
        fields = ("id", "roll_number", "name", "department", "department_name")

class CourseSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    enrolled_count = serializers.IntegerField(read_only=True)
    seats_left = serializers.SerializerMethodField()
    def get_seats_left(self, obj):
        return max(0, obj.capacity - obj.enrolled_count)

    class Meta:
        model = Course
        fields = ("id", "code", "name", "department", "department_name", "instructor",
                  "capacity", "description", "enrolled_count", "seats_left")

class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    roll_number = serializers.CharField(source="student.roll_number", read_only=True)
    course_name = serializers.CharField(source="course.name", read_only=True)
    course_code = serializers.CharField(source="course.code", read_only=True)

    class Meta:
        model = Enrollment
        fields = ("id", "student", "student_name", "roll_number", "course",
                  "course_name", "course_code", "enrolled_at")
        read_only_fields = fields

class EnrollmentCreateSerializer(serializers.Serializer):
    course = serializers.PrimaryKeyRelatedField(queryset=Course.objects.all())
