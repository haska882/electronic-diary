from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = "student", "Ученик"
        TEACHER = "teacher", "Учитель"
        ADMIN = "admin", "Администратор школы"

    role = models.CharField("Роль", max_length=12, choices=Role.choices, default=Role.STUDENT)

    def __str__(self):
        return self.get_full_name() or self.username


class SchoolClass(models.Model):
    name = models.CharField("Класс", max_length=30)
    academic_year = models.CharField("Учебный год", max_length=20, help_text="Например, 2026–2027")

    class Meta:
        ordering = ["name"]
        constraints = [models.UniqueConstraint(fields=["name", "academic_year"], name="unique_class_year")]
        verbose_name = "класс"
        verbose_name_plural = "классы"

    def __str__(self):
        return f"{self.name} ({self.academic_year})"


class Subject(models.Model):
    name = models.CharField("Название предмета", max_length=100, unique=True)
    description = models.TextField("Описание", blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "предмет"
        verbose_name_plural = "предметы"

    def __str__(self):
        return self.name


class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="student_profile", limit_choices_to={"role": User.Role.STUDENT}, verbose_name="Ученик")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="students", verbose_name="Класс")

    class Meta:
        verbose_name = "профиль ученика"
        verbose_name_plural = "профили учеников"

    def __str__(self):
        return f"{self.user} — {self.school_class.name}"


class TeacherProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="teacher_profile", limit_choices_to={"role": User.Role.TEACHER}, verbose_name="Учитель")

    class Meta:
        verbose_name = "профиль учителя"
        verbose_name_plural = "профили учителей"

    def __str__(self):
        return str(self.user)


class TeachingAssignment(models.Model):
    teacher = models.ForeignKey(User, on_delete=models.CASCADE, related_name="teaching_assignments", limit_choices_to={"role": User.Role.TEACHER}, verbose_name="Учитель")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="teaching_assignments", verbose_name="Класс")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="teaching_assignments", verbose_name="Предмет")

    class Meta:
        ordering = ["school_class__name", "subject__name"]
        constraints = [models.UniqueConstraint(fields=["teacher", "school_class", "subject"], name="unique_teaching_assignment")]
        verbose_name = "назначение учителя"
        verbose_name_plural = "назначения учителей"

    def __str__(self):
        return f"{self.teacher} — {self.subject} — {self.school_class.name}"


class Grade(models.Model):
    class GradeType(models.TextChoices):
        TEST = "test", "Контрольная"
        CLASSWORK = "classwork", "Самостоятельная"
        HOMEWORK = "homework", "Домашняя работа"
        ORAL = "oral", "Ответ у доски"
        OTHER = "other", "Другое"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="grades", verbose_name="Ученик")
    teacher = models.ForeignKey(User, on_delete=models.PROTECT, related_name="given_grades", verbose_name="Учитель")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="grades", verbose_name="Предмет")
    value = models.PositiveSmallIntegerField("Оценка", choices=[(n, str(n)) for n in range(2, 6)])
    grade_type = models.CharField("Тип работы", max_length=12, choices=GradeType.choices, default=GradeType.OTHER)
    comment = models.CharField("Комментарий", max_length=500, blank=True)
    created_at = models.DateField("Дата", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "оценка"
        verbose_name_plural = "оценки"

    def clean(self):
        if self.student_id and self.teacher_id and self.subject_id:
            if not TeachingAssignment.objects.filter(teacher_id=self.teacher_id, school_class_id=self.student.school_class_id, subject_id=self.subject_id).exists():
                raise ValidationError("У учителя нет назначения на этот класс и предмет.")

    def __str__(self):
        return f"{self.student.user} — {self.subject}: {self.value}"


class Homework(models.Model):
    title = models.CharField("Название", max_length=160)
    description = models.TextField("Описание")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="homework", verbose_name="Предмет")
    teacher = models.ForeignKey(User, on_delete=models.PROTECT, related_name="created_homework", verbose_name="Учитель")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="homework", verbose_name="Класс")
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    deadline = models.DateField("Срок выполнения")

    class Meta:
        ordering = ["deadline", "-created_at"]
        verbose_name = "домашнее задание"
        verbose_name_plural = "домашние задания"

    def clean(self):
        if self.teacher_id and self.school_class_id and self.subject_id and not TeachingAssignment.objects.filter(teacher_id=self.teacher_id, school_class_id=self.school_class_id, subject_id=self.subject_id).exists():
            raise ValidationError("Учитель не назначен на этот класс и предмет.")

    def __str__(self):
        return self.title


class Lesson(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Понедельник"
        TUESDAY = 1, "Вторник"
        WEDNESDAY = 2, "Среда"
        THURSDAY = 3, "Четверг"
        FRIDAY = 4, "Пятница"
        SATURDAY = 5, "Суббота"
        SUNDAY = 6, "Воскресенье"

    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="lessons", verbose_name="Класс")
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="lessons", verbose_name="Предмет")
    teacher = models.ForeignKey(User, on_delete=models.PROTECT, related_name="lessons", verbose_name="Учитель")
    weekday = models.PositiveSmallIntegerField("День недели", choices=Weekday.choices)
    lesson_number = models.PositiveSmallIntegerField("Номер урока")
    start_time = models.TimeField("Начало")
    end_time = models.TimeField("Окончание")
    classroom = models.CharField("Кабинет", max_length=30, blank=True)

    class Meta:
        ordering = ["weekday", "lesson_number"]
        constraints = [models.UniqueConstraint(fields=["school_class", "weekday", "lesson_number"], name="unique_class_lesson_slot")]
        verbose_name = "урок в расписании"
        verbose_name_plural = "расписание"

    def clean(self):
        errors = {}
        if self.start_time and self.end_time and self.end_time <= self.start_time:
            errors["end_time"] = "Окончание должно быть позже начала."
        if self.teacher_id and self.school_class_id and self.subject_id and not TeachingAssignment.objects.filter(teacher_id=self.teacher_id, school_class_id=self.school_class_id, subject_id=self.subject_id).exists():
            errors["teacher"] = "Учитель не назначен на этот класс и предмет."
        if errors:
            raise ValidationError(errors)

    def __str__(self):
        return f"{self.get_weekday_display()}, урок {self.lesson_number}: {self.subject}"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "Присутствовал"
        ABSENT = "absent", "Отсутствовал"
        LATE = "late", "Опоздал"
        EXCUSED = "excused", "Уважительная причина"

    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="attendance", verbose_name="Ученик")
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name="attendance", verbose_name="Урок")
    lesson_date = models.DateField("Дата урока")
    status = models.CharField("Статус", max_length=10, choices=Status.choices)
    comment = models.CharField("Комментарий", max_length=500, blank=True)
    marked_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name="marked_attendance", verbose_name="Отметил")

    class Meta:
        ordering = ["-lesson_date", "lesson__lesson_number"]
        constraints = [models.UniqueConstraint(fields=["student", "lesson", "lesson_date"], name="unique_student_lesson_attendance")]
        verbose_name = "отметка посещаемости"
        verbose_name_plural = "посещаемость"

    def clean(self):
        if self.student_id and self.lesson_id and self.student.school_class_id != self.lesson.school_class_id:
            raise ValidationError("Ученик не относится к классу этого урока.")


class Announcement(models.Model):
    title = models.CharField("Заголовок", max_length=160)
    content = models.TextField("Текст объявления")
    teacher = models.ForeignKey(User, on_delete=models.PROTECT, related_name="announcements", verbose_name="Автор")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.CASCADE, related_name="announcements", verbose_name="Класс")
    created_at = models.DateTimeField("Опубликовано", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "объявление"
        verbose_name_plural = "объявления"

    def __str__(self):
        return self.title


class AuditLog(models.Model):
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="audit_events", verbose_name="Пользователь")
    action = models.CharField("Действие", max_length=60)
    entity_type = models.CharField("Тип объекта", max_length=60)
    entity_id = models.CharField("ID объекта", max_length=40)
    timestamp = models.DateTimeField("Время", auto_now_add=True)
    details = models.JSONField("Подробности", default=dict, blank=True)

    class Meta:
        ordering = ["-timestamp"]
        verbose_name = "запись аудита"
        verbose_name_plural = "журнал аудита"

    def __str__(self):
        return f"{self.timestamp:%Y-%m-%d %H:%M} — {self.action} {self.entity_type}#{self.entity_id}"
