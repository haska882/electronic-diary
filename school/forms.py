from django import forms
from django.db.models import Q

from .models import Announcement, Attendance, Grade, Homework, Lesson, SchoolClass, Subject, TeachingAssignment


class DateInput(forms.DateInput):
    input_type = "date"


class GradeForm(forms.ModelForm):
    class Meta:
        model = Grade
        fields = ["student", "subject", "value", "grade_type", "comment"]

    def __init__(self, *args, teacher, **kwargs):
        super().__init__(*args, **kwargs)
        assignments = TeachingAssignment.objects.filter(teacher=teacher).select_related("school_class", "subject")
        self.assignment_pairs = {(a.school_class_id, a.subject_id) for a in assignments}
        self.fields["student"].queryset = self.fields["student"].queryset.filter(school_class__teaching_assignments__teacher=teacher).select_related("user", "school_class").distinct()
        self.fields["subject"].queryset = Subject.objects.filter(teaching_assignments__teacher=teacher).distinct()

    def clean(self):
        cleaned = super().clean()
        student, subject = cleaned.get("student"), cleaned.get("subject")
        if student and subject and (student.school_class_id, subject.id) not in self.assignment_pairs:
            raise forms.ValidationError("Выберите ученика и предмет из одного из ваших назначений.")
        return cleaned


class HomeworkForm(forms.ModelForm):
    deadline = forms.DateField(label="Срок выполнения", widget=DateInput)

    class Meta:
        model = Homework
        fields = ["title", "description", "school_class", "subject", "deadline"]

    def __init__(self, *args, teacher, **kwargs):
        super().__init__(*args, **kwargs)
        self.assignment_pairs = set(TeachingAssignment.objects.filter(teacher=teacher).values_list("school_class_id", "subject_id"))
        self.fields["school_class"].queryset = SchoolClass.objects.filter(teaching_assignments__teacher=teacher).distinct()
        self.fields["subject"].queryset = Subject.objects.filter(teaching_assignments__teacher=teacher).distinct()

    def clean(self):
        cleaned = super().clean()
        school_class, subject = cleaned.get("school_class"), cleaned.get("subject")
        if school_class and subject and (school_class.id, subject.id) not in self.assignment_pairs:
            raise forms.ValidationError("Выбранный предмет не назначен вам в этом классе.")
        return cleaned


class AttendanceForm(forms.ModelForm):
    lesson_date = forms.DateField(label="Дата урока", widget=DateInput)

    class Meta:
        model = Attendance
        fields = ["lesson", "student", "lesson_date", "status", "comment"]

    def __init__(self, *args, teacher, **kwargs):
        super().__init__(*args, **kwargs)
        assignments = TeachingAssignment.objects.filter(teacher=teacher)
        scope, first = Q(), True
        for class_id, subject_id in assignments.values_list("school_class_id", "subject_id"):
            pair = Q(school_class_id=class_id, subject_id=subject_id)
            scope = pair if first else scope | pair
            first = False
        lesson_scope = Q(pk__in=[]) if first else scope
        self.fields["lesson"].queryset = Lesson.objects.filter(teacher=teacher).filter(lesson_scope).select_related("school_class", "subject")
        self.fields["student"].queryset = self.fields["student"].queryset.filter(school_class__in=assignments.values("school_class")).select_related("user", "school_class").distinct()

    def clean(self):
        cleaned = super().clean()
        lesson, student = cleaned.get("lesson"), cleaned.get("student")
        if lesson and student and lesson.school_class_id != student.school_class_id:
            raise forms.ValidationError("Ученик должен относиться к классу выбранного урока.")
        return cleaned


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ["title", "content", "school_class"]

    def __init__(self, *args, teacher, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["school_class"].queryset = SchoolClass.objects.filter(teaching_assignments__teacher=teacher).distinct()

