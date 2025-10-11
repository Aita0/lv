from django.contrib import admin
from django.utils import timezone
from .models import City, Category, Employer, Candidate, Skill, Job, CandidateSkill, JobSkill, Application
from django.http import HttpResponse
from reportlab.pdfgen import canvas


class CandidateSkillInline(admin.TabularInline):
    model = CandidateSkill
    extra = 1
    raw_id_fields = ("skill",)


class JobSkillInline(admin.TabularInline):
    model = JobSkill
    extra = 1
    raw_id_fields = ("skill",)


@admin.register(City)
class CityAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "region", "country", "code")
    search_fields = ("name", "country")
    list_filter = ("country",)
    ordering = ("name",)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name")
    search_fields = ("name",)


@admin.register(Employer)
class EmployerAdmin(admin.ModelAdmin):
    list_display = ("id", "company_name", "email", "city", "contact_person")
    list_display_links = ("id", "company_name")
    search_fields = ("company_name", "email")
    list_filter = ("city", "created_at")
    date_hierarchy = "created_at"
    raw_id_fields = ("city",)
    readonly_fields = ("created_at", "updated_at")


@admin.register(Candidate)
class CandidateAdmin(admin.ModelAdmin):
    list_display = ("id", "first_name", "last_name", "email", "city", "desired_position", "salary_expectation", "days_since_created")
    search_fields = ("first_name", "last_name", "email", "desired_position")
    list_filter = ("city", "created_at")
    inlines = [CandidateSkillInline]
    raw_id_fields = ("city",)
    readonly_fields = ("created_at", "updated_at")
    actions = ["export_as_pdf"]

    def export_as_pdf(self, request, queryset):
        response = HttpResponse(content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="candidates.pdf"'
        p = canvas.Canvas(response)
        y = 800
        for obj in queryset:
            p.drawString(100, y, f"{obj.first_name} {obj.last_name} — {obj.email}")
            y -= 20
        p.save()
        return response

    export_as_pdf.short_description = "Экспортировать выбранных кандидатов в PDF"


    
    @admin.display(description="Дней с момента добавления")
    def days_since_created(self, obj):
        return (timezone.now() - obj.created_at).days


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "added_by_candidate", "created_at")
    search_fields = ("name",)
    list_filter = ("created_at",)
    raw_id_fields = ("added_by_candidate",)
    readonly_fields = ("created_at",)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("id", "title", "employer", "city", "category", "published_at")
    search_fields = ("title", "employer__company_name")
    list_filter = ("city", "category", "employment_type", "published_at")
    date_hierarchy = "published_at"
    inlines = [JobSkillInline]
    raw_id_fields = ("employer", "city", "category")
    readonly_fields = ("created_at", "updated_at")


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("id", "candidate", "job", "status", "application_date")
    search_fields = ("candidate__first_name", "candidate__last_name", "job__title")
    list_filter = ("status", "application_date")
    date_hierarchy = "application_date"
    raw_id_fields = ("candidate", "job")
    readonly_fields = ("created_at", "updated_at")
    actions = ["mark_as_viewed"]

    def mark_as_viewed(self, request, queryset):
        queryset.update(status="viewed")
    mark_as_viewed.short_description = "Пометить как просмотренные"
