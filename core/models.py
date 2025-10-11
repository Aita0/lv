from django.db import models
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta


class City(models.Model):
    name = models.CharField("Название города", max_length=255)
    region = models.CharField("Регион", max_length=255, blank=True, null=True)
    country = models.CharField("Страна", max_length=255)
    code = models.CharField("Код города", max_length=10, blank=True, null=True)

    class Meta:
        verbose_name = "Город"
        verbose_name_plural = "Города"
        ordering = ("name",)

    def __str__(self):
        return f"{self.name} ({self.country})"


class Category(models.Model):
    name = models.CharField("Категория работы", max_length=255)
    description = models.TextField("Описание", blank=True, null=True)

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ("name",)

    def __str__(self):
        return self.name


class Employer(models.Model):
    company_name = models.CharField("Название компании", max_length=255)
    description = models.TextField("Описание", blank=True, null=True)
    address = models.CharField("Адрес", max_length=255, blank=True, null=True)
    city = models.ForeignKey(
        City, on_delete=models.SET_NULL, blank=True, null=True,
        related_name="employers", verbose_name="Город"
    )
    contact_person = models.CharField("Контактное лицо", max_length=255, blank=True, null=True)
    email = models.EmailField("Email", unique=True)
    phone_number = models.CharField("Телефон", max_length=20, blank=True, null=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)
    website = models.URLField("Сайт компании", blank=True, null=True)

    class Meta:
        verbose_name = "Работодатель"
        verbose_name_plural = "Работодатели"
        ordering = ("company_name",)

    def __str__(self):
        return self.company_name


class Candidate(models.Model):
    first_name = models.CharField("Имя", max_length=255)
    last_name = models.CharField("Фамилия", max_length=255)
    email = models.EmailField("Email", unique=True)
    phone_number = models.CharField("Телефон", max_length=20, blank=True, null=True)
    birth_date = models.DateField("Дата рождения", blank=True, null=True)
    education = models.TextField("Образование", blank=True, null=True)
    experience = models.TextField("Опыт работы", blank=True, null=True)
    desired_position = models.CharField("Желаемая должность", max_length=255, blank=True, null=True)
    salary_expectation = models.DecimalField("Ожид. зарплата", max_digits=10, decimal_places=2, blank=True, null=True)
    resume = models.FileField("Резюме", upload_to="resumes/", blank=True, null=True)
    city = models.ForeignKey(
        City, on_delete=models.SET_NULL, blank=True, null=True,
        related_name="candidates", verbose_name="Город"
    )
    photo = models.ImageField("Фотография", upload_to="candidates/", blank=True, null=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)
    portfolio = models.URLField("Портфолио", blank=True, null=True)
    skills = models.ManyToManyField(
        "Skill",
        through="CandidateSkill",
        related_name="candidates",
        verbose_name="Навыки"
    )

    class Meta:
        verbose_name = "Кандидат"
        verbose_name_plural = "Кандидаты"
        ordering = ("last_name", "first_name")

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def age_days(self):
        return (timezone.now() - self.created_at).days

    def get_absolute_url(self):
        return reverse("candidate_detail", args=[self.pk])


class Skill(models.Model):
    name = models.CharField("Навык", max_length=255, unique=True)
    description = models.TextField("Описание", blank=True, null=True)
    created_at = models.DateTimeField("Дата добавления", auto_now_add=True)
    added_by_candidate = models.ForeignKey(
        Candidate, on_delete=models.SET_NULL, blank=True, null=True,
        related_name="added_skills", verbose_name="Добавил кандидат"
    )

    class Meta:
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"
        ordering = ("name",)

    def __str__(self):
        return self.name

    def is_recent(self, days: int = 7) -> bool:
        return self.created_at >= timezone.now() - timedelta(days=days)


class JobQuerySet(models.QuerySet):
    def active(self):
        return self.filter(published_at__isnull=False)

    def published_last(self, days=7):
        return self.filter(published_at__gte=timezone.now() - timedelta(days=days))

    def with_salary(self):
        return self.filter(salary_from__isnull=False) | self.filter(salary_to__isnull=False)

    def in_city(self, city_name: str):
        return self.filter(city__name__iexact=city_name)


class JobManager(models.Manager):
    def get_queryset(self):
        return JobQuerySet(self.model, using=self._db)

    def active(self): return self.get_queryset().active()
    def published_last(self, days=7): return self.get_queryset().published_last(days=days)
    def in_city(self, city_name): return self.get_queryset().in_city(city_name)
    def with_salary(self): return self.get_queryset().with_salary()


class Job(models.Model):
    class EmploymentType(models.TextChoices):
        FULL = "full", "Полная"
        PART = "part", "Частичная"
        REMOTE = "remote", "Удалённая"

    employer = models.ForeignKey(
        Employer, on_delete=models.CASCADE,
        related_name="jobs", verbose_name="Работодатель"
    )
    title = models.CharField("Название вакансии", max_length=255)
    description = models.TextField("Описание", blank=True, null=True)
    requirements = models.TextField("Требования", blank=True, null=True)
    experience_required = models.CharField("Опыт работы", max_length=255, blank=True, null=True)
    salary_from = models.DecimalField("Зарплата от", max_digits=10, decimal_places=2, blank=True, null=True)
    salary_to = models.DecimalField("Зарплата до", max_digits=10, decimal_places=2, blank=True, null=True)
    employment_type = models.CharField("Тип занятости", max_length=50, choices=EmploymentType.choices)
    city = models.ForeignKey(
        City, on_delete=models.SET_NULL, blank=True, null=True,
        related_name="jobs", verbose_name="Город"
    )
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, blank=True, null=True,
        related_name="jobs", verbose_name="Категория работы"
    )
    published_at = models.DateTimeField("Дата публикации", default=timezone.now)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)
    skills = models.ManyToManyField("Skill", through="JobSkill", related_name="jobs", verbose_name="Навыки")

    objects = JobManager()

    class Meta:
        verbose_name = "Вакансия"
        verbose_name_plural = "Вакансии"
        ordering = ("-published_at", "title")

    def __str__(self):
        return f"{self.title} ({self.employer.company_name})"

    @property
    def is_recent(self):
        return self.published_at >= timezone.now() - timedelta(days=7)

    def get_absolute_url(self):
        return reverse("job_detail", args=[self.pk])


class CandidateSkill(models.Model):
    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE)
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE)
    added_at = models.DateTimeField("Добавлено", auto_now_add=True)

    class Meta:
        verbose_name = "Навык кандидата"
        verbose_name_plural = "Навыки кандидата"
        unique_together = ("candidate", "skill")

    def __str__(self):
        return f"{self.candidate} → {self.skill}"



class JobSkill(models.Model):
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="job_skill_links", verbose_name="Вакансия")
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name="job_skill_links", verbose_name="Навык")

    class Meta:
        verbose_name = "Навык вакансии"
        verbose_name_plural = "Навыки вакансий"
        unique_together = (("job", "skill"),)

    def __str__(self):
        return f"{self.job} — {self.skill}"


class Application(models.Model):
    class Status(models.TextChoices):
        SENT = "sent", "Отправлен"
        VIEWED = "viewed", "Просмотрен"
        INVITED = "invited", "Приглашён"
        REJECTED = "rejected", "Отказ"

    candidate = models.ForeignKey(Candidate, on_delete=models.CASCADE, related_name="applications", verbose_name="Кандидат")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications", verbose_name="Вакансия")
    cover_letter = models.TextField("Сопроводительное письмо", blank=True, null=True)
    status = models.CharField("Статус", max_length=50, choices=Status.choices, default=Status.SENT)
    application_date = models.DateTimeField("Дата отклика", auto_now_add=True)
    created_at = models.DateTimeField("Создано", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    class Meta:
        verbose_name = "Отклик"
        verbose_name_plural = "Отклики"
        ordering = ("-application_date",)

    def __str__(self):
        return f"{self.candidate} → {self.job}"

    def is_stale(self, days: int = 14) -> bool:
        return self.application_date < timezone.now() - timedelta(days=days)
