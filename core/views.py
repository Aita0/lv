from datetime import timedelta

from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Avg, Count, DecimalField, Q
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.urls import reverse

from .forms import JobForm
from .models import (
    Application,
    Candidate,
    Category,
    City,
    Employer,
    Job,
    Skill,
)



def home(request):
    now = timezone.now()
    last_week = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)
    recent_applications_range = now - timedelta(days=14)

    recent_jobs = (
        Job.objects.active()
        .select_related("employer", "city", "category")
        .prefetch_related("skills")
        .filter(published_at__gte=last_week)
        .order_by("-published_at")[:5]
    )

    long_open_jobs = (
        Job.objects.select_related("employer", "city")
        .filter(created_at__lte=month_ago)
        .order_by("created_at")[:5]
    )

    recent_applications = (
        Application.objects.select_related("candidate", "job")
        .filter(application_date__gte=recent_applications_range)
        .order_by("-application_date")[:5]
    )

    category_stats = list(
        Category.objects.annotate(job_count=Count("jobs"))
        .order_by("-job_count", "name")[:5]
    )
    city_salary_stats = list(
        City.objects.annotate(
            avg_salary=Avg(
                Coalesce("jobs__salary_from", 0, output_field=DecimalField())
            )
        )
        .order_by("-avg_salary", "name")[:5]
    )
    employer_activity = list(
        Employer.objects.annotate(applications_total=Count("jobs__applications"))
        .order_by("-applications_total", "company_name")[:5]
    )

    candidate_contacts = list(
        Candidate.objects.select_related("city")
        .values("first_name", "last_name", "email", "city__name")[:5]
    )
    popular_skills = list(
        Skill.objects.values_list("name", flat=True).order_by("name")[:10]
    )

    job_total = Job.objects.count()
    has_candidates = Candidate.objects.exists()

    top_category = category_stats[0] if category_stats else None
    top_city = city_salary_stats[0] if city_salary_stats else None
    top_employer = employer_activity[0] if employer_activity else None

    formatted_job_total = f"{job_total:,}".replace(",", " ")
    formatted_city_salary = (
        f"≈ {top_city.avg_salary:,.0f} ₽".replace(",", " ")
        if top_city and top_city.avg_salary is not None
        else "добавьте данные о зарплате"
    )
    formatted_category_caption = (
        f"{top_category.job_count} открытых позиций"
        if top_category
        else "статистика появится после публикаций"
    )
    formatted_employer_caption = (
        f"{top_employer.applications_total} откликов"
        if top_employer
        else "ожидаем первые отклики"
    )

    market_insights = [
        {
            "label": "Вакансий на сайте",
            "value": formatted_job_total,
            "caption": "активных предложений доступно прямо сейчас",
        },
        {
            "label": "Лидирующая категория",
            "value": top_category.name if top_category else "—",
            "caption": formatted_category_caption,
        },
        {
            "label": "Город с лучшей средней зарплатой",
            "value": top_city.name if top_city else "—",
            "caption": formatted_city_salary,
        },
        {
            "label": "Самый отзывчивый работодатель",
            "value": top_employer.company_name if top_employer else "—",
            "caption": formatted_employer_caption,
        },
    ]

    homepage_goals = [
        {
            "title": "Подобрать актуальные вакансии",
            "description": "Просматривайте свежие предложения и фильтруйте по городу или формату работы.",
            "url": reverse("job_list"),
            "cta": "Открыть каталог",
        },
        {
            "title": "Изучить рынок труда",
            "description": "Сравнивайте категории и города по средней зарплате, чтобы планировать переход.",
            "url": reverse("reports"),
            "cta": "Смотреть аналитику",
        },
        {
            "title": "Следить за откликами",
            "description": "Получайте мгновенный доступ к активности кандидатов и управлению вакансиями.",
            "url": reverse("job_create"),
            "cta": "Разместить вакансию",
        },
    ]

    search_city = request.GET.get("city", "")
    remote_only = request.GET.get("remote") == "1"

    context = {
        "recent_jobs": recent_jobs,
        "long_open_jobs": long_open_jobs,
        "recent_applications": recent_applications,
        "category_stats": category_stats,
        "city_salary_stats": city_salary_stats,
        "employer_activity": employer_activity,
        "candidate_contacts": candidate_contacts,
        "popular_skills": popular_skills,
        "now": now,
        "job_total": job_total,
        "has_candidates": has_candidates,
        "last_week": last_week,
        "month_ago": month_ago,
        "recent_applications_range": recent_applications_range,
        "search_query": request.GET.get("q", ""),
        "search_city": search_city,
        "remote_only": remote_only,
        "market_insights": market_insights,
        "homepage_goals": homepage_goals,
    }

    return render(request, "core/home.html", context)



def job_create(request):
    if request.method == "POST":
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save()
            return redirect("job_detail", pk=job.pk) 
    else:
        form = JobForm()
    return render(request, "core/job_form.html", {"form": form})



def job_update(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if request.method == "POST":
        form = JobForm(request.POST, instance=job)
        if form.is_valid():
            form.save()
            return redirect("job_detail", pk=job.pk)
    else:
        form = JobForm(instance=job)
    return render(request, "core/job_form.html", {"form": form, "job": job})



def job_delete(request, pk):
    job = get_object_or_404(Job, pk=pk)
    if request.method == "POST":
        job.delete()
        return redirect("job_list")
    return render(request, "core/job_confirm_delete.html", {"job": job})



def job_list(request):
    q_raw = request.GET.get("q", "")
    q = q_raw.strip()
    city = request.GET.get("city", "")
    remote_only = request.GET.get("remote") == "1"

    qs = Job.objects.active().select_related("employer", "city", "category")

    if q:
        normalized = q.replace("-", " ")
        search_terms = [term for term in normalized.split() if term]

        text_lookup = (
            Q(title__icontains=q)
            | Q(employer__company_name__icontains=q)
            | Q(description__contains=q)
        )

        for term in search_terms:
            text_lookup |= Q(title__icontains=term) | Q(description__contains=term)

        qs = qs.filter(text_lookup).distinct()

    if city:
        qs = qs.filter(city__name__iexact=city)

    if remote_only:
        qs = qs.filter(employment_type=Job.EmploymentType.REMOTE)

    qs = qs.exclude(salary_to__lt=1000)
    qs = qs.order_by("-published_at", "title")

    return render(
        request,
        "core/job_list.html",
        {
            "jobs": qs,
            "search_query": q,
            "selected_city": city,
            "remote_only": remote_only,
            "category_slug": "",
        },
    )


def job_detail(request, pk):
    job = get_object_or_404(
        Job.objects.select_related("employer", "city", "category")
        .prefetch_related("skills", "applications__candidate")
        .all(),
        pk=pk,
    )

    applications = job.applications.select_related("candidate").order_by(
        "-application_date"
    )
    application_stats = applications.aggregate(
        total=Count("id"),
        invited=Count("id", filter=Q(status=Application.Status.INVITED)),
        rejected=Count("id", filter=Q(status=Application.Status.REJECTED)),
    )

    similar_jobs = (
        Job.objects.select_related("employer", "city")
        .filter(category=job.category)
        .exclude(pk=job.pk)
        .order_by("-published_at")[:5]
    )

    skill_names = list(job.skills.values_list("name", flat=True))

    return render(
        request,
        "core/job_detail.html",
        {
            "job": job,
            "applications": applications,
            "application_stats": application_stats,
            "similar_jobs": similar_jobs,
            "skill_names": skill_names,
        },
    )


def candidate_detail(request, pk):
    cand = get_object_or_404(Candidate.objects.select_related("city").prefetch_related("applications__job"), pk=pk)
    apps = cand.applications.select_related("job").order_by("-application_date")
    return render(request, "core/candidate_detail.html", {"candidate": cand, "applications": apps})


def jobs_by_category_slug(request, slug):
    qs = Job.objects.filter(category__name__iexact=slug.replace("-", " "))
    return render(
        request,
        "core/job_list.html",
        {
            "jobs": qs,
            "category_slug": slug,
            "search_query": "",
            "selected_city": "",
            "remote_only": False,
        },
    )


def reports(request):
    cats = Category.objects.annotate(job_count=Count("jobs")).order_by("-job_count")
    candidate_values = Candidate.objects.values("first_name", "email")

    category_names = Category.objects.values_list("name", flat=True)


    job_count = Job.objects.count()
    has_candidates = Candidate.objects.exists()
    adjusted_jobs = Job.objects.filter(salary_from__lt=5000)
    adjusted_total = adjusted_jobs.update(salary_from=5000)

    cities = City.objects.annotate(
        avg_salary=Avg(
            Coalesce("jobs__salary_from", 0, output_field=DecimalField())
        )
    ).order_by("-avg_salary")

    
    
    employers = Employer.objects.annotate(
        applications_total=Count("jobs__applications")
    ).order_by("-applications_total")[:10]

    return render(
        request,
        "core/reports.html",
        {
            "cats": cats,
            "cities": cities,
            "employers": employers,
            "candidate_values": candidate_values,
            "category_names": category_names,
            "job_count": job_count,
            "has_candidates": has_candidates,
            "adjusted_total": adjusted_total,
        },
    )
