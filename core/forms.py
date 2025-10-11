from django import forms
from .models import Job

class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ["employer", "title", "description", "requirements", "experience_required",
                  "salary_from", "salary_to", "employment_type", "city", "category"]
