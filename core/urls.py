from django.urls import path, re_path
from . import views

urlpatterns = [
    path("jobs/", views.job_list, name="job_list"),
    path("jobs/<int:pk>/", views.job_detail, name="job_detail"),
    path("candidates/<int:pk>/", views.candidate_detail, name="candidate_detail"),
    re_path(r"^jobs/category/(?P<slug>[\w-]+)/$", views.jobs_by_category_slug, name="jobs_by_category_slug"),
    path("reports/", views.reports, name="reports"),
    path("jobs/add/", views.job_create, name="job_create"),
    path("jobs/<int:pk>/edit/", views.job_update, name="job_update"),
    path("jobs/<int:pk>/delete/", views.job_delete, name="job_delete"),
    path("", views.home, name="home")
]
