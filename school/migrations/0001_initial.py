import django.contrib.auth.models
import django.contrib.auth.validators
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [("auth", "0012_alter_user_first_name_max_length")]

    operations = [
        migrations.CreateModel(
            name="SchoolClass",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=30, verbose_name="Класс")),
                ("academic_year", models.CharField(help_text="Например, 2026–2027", max_length=20, verbose_name="Учебный год")),
            ],
            options={"verbose_name": "класс", "verbose_name_plural": "классы", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="Subject",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100, unique=True, verbose_name="Название предмета")),
                ("description", models.TextField(blank=True, verbose_name="Описание")),
            ],
            options={"verbose_name": "предмет", "verbose_name_plural": "предметы", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="User",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("password", models.CharField(max_length=128, verbose_name="password")),
                ("last_login", models.DateTimeField(blank=True, null=True, verbose_name="last login")),
                ("is_superuser", models.BooleanField(default=False, help_text="Designates that this user has all permissions without explicitly assigning them.", verbose_name="superuser status")),
                ("username", models.CharField(error_messages={"unique": "A user with that username already exists."}, help_text="Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.", max_length=150, unique=True, validators=[django.contrib.auth.validators.UnicodeUsernameValidator()], verbose_name="username")),
                ("first_name", models.CharField(blank=True, max_length=150, verbose_name="first name")),
                ("last_name", models.CharField(blank=True, max_length=150, verbose_name="last name")),
                ("email", models.EmailField(blank=True, max_length=254, verbose_name="email address")),
                ("is_staff", models.BooleanField(default=False, help_text="Designates whether the user can log into this admin site.", verbose_name="staff status")),
                ("is_active", models.BooleanField(default=True, help_text="Designates whether this user should be treated as active. Unselect this instead of deleting accounts.", verbose_name="active")),
                ("date_joined", models.DateTimeField(default=django.utils.timezone.now, verbose_name="date joined")),
                ("role", models.CharField(choices=[("student", "Ученик"), ("teacher", "Учитель"), ("admin", "Администратор школы")], default="student", max_length=12, verbose_name="Роль")),
                ("groups", models.ManyToManyField(blank=True, help_text="The groups this user belongs to. A user will get all permissions granted to each of their groups.", related_name="user_set", related_query_name="user", to="auth.group", verbose_name="groups")),
                ("user_permissions", models.ManyToManyField(blank=True, help_text="Specific permissions for this user.", related_name="user_set", related_query_name="user", to="auth.permission", verbose_name="user permissions")),
            ],
            options={"verbose_name": "user", "verbose_name_plural": "users", "abstract": False},
            managers=[("objects", django.contrib.auth.models.UserManager())],
        ),
        migrations.CreateModel(
            name="TeacherProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("user", models.OneToOneField(limit_choices_to={"role": "teacher"}, on_delete=django.db.models.deletion.CASCADE, related_name="teacher_profile", to="school.user", verbose_name="Учитель")),
            ],
            options={"verbose_name": "профиль учителя", "verbose_name_plural": "профили учителей"},
        ),
        migrations.CreateModel(
            name="StudentProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("school_class", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="students", to="school.schoolclass", verbose_name="Класс")),
                ("user", models.OneToOneField(limit_choices_to={"role": "student"}, on_delete=django.db.models.deletion.CASCADE, related_name="student_profile", to="school.user", verbose_name="Ученик")),
            ],
            options={"verbose_name": "профиль ученика", "verbose_name_plural": "профили учеников"},
        ),
        migrations.CreateModel(
            name="TeachingAssignment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("school_class", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="teaching_assignments", to="school.schoolclass", verbose_name="Класс")),
                ("subject", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="teaching_assignments", to="school.subject", verbose_name="Предмет")),
                ("teacher", models.ForeignKey(limit_choices_to={"role": "teacher"}, on_delete=django.db.models.deletion.CASCADE, related_name="teaching_assignments", to="school.user", verbose_name="Учитель")),
            ],
            options={"verbose_name": "назначение учителя", "verbose_name_plural": "назначения учителей", "ordering": ["school_class__name", "subject__name"]},
        ),
        migrations.CreateModel(
            name="Lesson",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("weekday", models.PositiveSmallIntegerField(choices=[(0, "Понедельник"), (1, "Вторник"), (2, "Среда"), (3, "Четверг"), (4, "Пятница"), (5, "Суббота"), (6, "Воскресенье")], verbose_name="День недели")),
                ("lesson_number", models.PositiveSmallIntegerField(verbose_name="Номер урока")),
                ("start_time", models.TimeField(verbose_name="Начало")),
                ("end_time", models.TimeField(verbose_name="Окончание")),
                ("classroom", models.CharField(blank=True, max_length=30, verbose_name="Кабинет")),
                ("school_class", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="lessons", to="school.schoolclass", verbose_name="Класс")),
                ("subject", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="lessons", to="school.subject", verbose_name="Предмет")),
                ("teacher", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="lessons", to="school.user", verbose_name="Учитель")),
            ],
            options={"verbose_name": "урок в расписании", "verbose_name_plural": "расписание", "ordering": ["weekday", "lesson_number"]},
        ),
        migrations.CreateModel(
            name="Homework",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=160, verbose_name="Название")),
                ("description", models.TextField(verbose_name="Описание")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Создано")),
                ("deadline", models.DateField(verbose_name="Срок выполнения")),
                ("school_class", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="homework", to="school.schoolclass", verbose_name="Класс")),
                ("subject", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="homework", to="school.subject", verbose_name="Предмет")),
                ("teacher", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="created_homework", to="school.user", verbose_name="Учитель")),
            ],
            options={"verbose_name": "домашнее задание", "verbose_name_plural": "домашние задания", "ordering": ["deadline", "-created_at"]},
        ),
        migrations.CreateModel(
            name="Grade",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("value", models.PositiveSmallIntegerField(choices=[(2, "2"), (3, "3"), (4, "4"), (5, "5")], verbose_name="Оценка")),
                ("grade_type", models.CharField(choices=[("test", "Контрольная"), ("classwork", "Самостоятельная"), ("homework", "Домашняя работа"), ("oral", "Ответ у доски"), ("other", "Другое")], default="other", max_length=12, verbose_name="Тип работы")),
                ("comment", models.CharField(blank=True, max_length=500, verbose_name="Комментарий")),
                ("created_at", models.DateField(auto_now_add=True, verbose_name="Дата")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="grades", to="school.studentprofile", verbose_name="Ученик")),
                ("subject", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="grades", to="school.subject", verbose_name="Предмет")),
                ("teacher", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="given_grades", to="school.user", verbose_name="Учитель")),
            ],
            options={"verbose_name": "оценка", "verbose_name_plural": "оценки", "ordering": ["-created_at", "-pk"]},
        ),
        migrations.CreateModel(
            name="Announcement",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=160, verbose_name="Заголовок")),
                ("content", models.TextField(verbose_name="Текст объявления")),
                ("created_at", models.DateTimeField(auto_now_add=True, verbose_name="Опубликовано")),
                ("school_class", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="announcements", to="school.schoolclass", verbose_name="Класс")),
                ("teacher", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="announcements", to="school.user", verbose_name="Автор")),
            ],
            options={"verbose_name": "объявление", "verbose_name_plural": "объявления", "ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="Attendance",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("lesson_date", models.DateField(verbose_name="Дата урока")),
                ("status", models.CharField(choices=[("present", "Присутствовал"), ("absent", "Отсутствовал"), ("late", "Опоздал"), ("excused", "Уважительная причина")], max_length=10, verbose_name="Статус")),
                ("comment", models.CharField(blank=True, max_length=500, verbose_name="Комментарий")),
                ("lesson", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attendance", to="school.lesson", verbose_name="Урок")),
                ("marked_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="marked_attendance", to="school.user", verbose_name="Отметил")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attendance", to="school.studentprofile", verbose_name="Ученик")),
            ],
            options={"verbose_name": "отметка посещаемости", "verbose_name_plural": "посещаемость", "ordering": ["-lesson_date", "lesson__lesson_number"]},
        ),
        migrations.CreateModel(
            name="AuditLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("action", models.CharField(max_length=60, verbose_name="Действие")),
                ("entity_type", models.CharField(max_length=60, verbose_name="Тип объекта")),
                ("entity_id", models.CharField(max_length=40, verbose_name="ID объекта")),
                ("timestamp", models.DateTimeField(auto_now_add=True, verbose_name="Время")),
                ("details", models.JSONField(blank=True, default=dict, verbose_name="Подробности")),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="audit_events", to="school.user", verbose_name="Пользователь")),
            ],
            options={"verbose_name": "запись аудита", "verbose_name_plural": "журнал аудита", "ordering": ["-timestamp"]},
        ),
        migrations.AddConstraint(model_name="schoolclass", constraint=models.UniqueConstraint(fields=("name", "academic_year"), name="unique_class_year")),
        migrations.AddConstraint(model_name="teachingassignment", constraint=models.UniqueConstraint(fields=("teacher", "school_class", "subject"), name="unique_teaching_assignment")),
        migrations.AddConstraint(model_name="lesson", constraint=models.UniqueConstraint(fields=("school_class", "weekday", "lesson_number"), name="unique_class_lesson_slot")),
        migrations.AddConstraint(model_name="attendance", constraint=models.UniqueConstraint(fields=("student", "lesson", "lesson_date"), name="unique_student_lesson_attendance")),
    ]
