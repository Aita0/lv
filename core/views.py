from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Count, Avg, Q, DecimalField
from django.db.models.functions import Coalesce
from django.utils import timezone
from .models import Job, Candidate, Category, City
from .forms import JobForm
from django.shortcuts import render


def home(request):
    return render(request, "core/home.html")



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
    q = request.GET.get("q", "")
    city = request.GET.get("city", "")
    remote_only = request.GET.get("remote") == "1"

    qs = Job.objects.active()

    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(employer__company_name__icontains=q))
        qs = qs.filter(title__icontains=q)
        qs = qs.filter(description__contains="Django")

    if city:
        qs = qs.filter(city__name__iexact=city)

    if remote_only:
        qs = qs.filter(employment_type=Job.EmploymentType.REMOTE)

    qs = qs.exclude(salary_to__lt=1000)
    qs = qs.order_by("-published_at", "title")

    return render(request, "core/job_list.html", {"jobs": qs})


def job_detail(request, pk):
    job = get_object_or_404(Job.objects.select_related("employer", "city", "category").prefetch_related("skills"), pk=pk)
    return render(request, "core/job_detail.html", {"job": job})


def candidate_detail(request, pk):
    cand = get_object_or_404(Candidate.objects.select_related("city").prefetch_related("applications__job"), pk=pk)
    apps = cand.applications.select_related("job").order_by("-application_date")
    return render(request, "core/candidate_detail.html", {"candidate": cand, "applications": apps})


def jobs_by_category_slug(request, slug):
    qs = Job.objects.filter(category__name__iexact=slug.replace("-", " "))
    return render(request, "core/job_list.html", {"jobs": qs, "category_slug": slug})


def reports(request):
    cats = Category.objects.annotate(job_count=Count("jobs")).order_by("-job_count")
    candidate_values = Candidate.objects.values("first_name", "email")

    category_names = Category.objects.values_list("name", flat=True)


    job_count = Job.objects.count()
    has_candidates = Candidate.objects.exists()
    Job.objects.filter(salary_from__lt=5000).update(salary_from=5000)

    cities = City.objects.annotate(
        avg_salary=Avg(
            Coalesce("jobs__salary_from", 0, output_field=DecimalField())
        )
    ).order_by("-avg_salary")

    
    from .models import Employer
    employers = Employer.objects.annotate(
        applications_total=Count("jobs__applications")
    ).order_by("-applications_total")[:10]

    return render(request, "core/reports.html", {
        "cats": cats,
        "cities": cities,
        "employers": employers,
    })
