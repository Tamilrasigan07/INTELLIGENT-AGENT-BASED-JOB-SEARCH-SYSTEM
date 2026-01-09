from django.db import models
from django.contrib.auth.models import User

class Profile(models.Model):
    USER_TYPES = (('student', 'Student'), ('company', 'Company'))
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    user_type = models.CharField(max_length=20, choices=USER_TYPES)

    # Student fields
    cgpa = models.FloatField(null=True, blank=True)
    experience = models.CharField(max_length=100, null=True, blank=True)
    resume = models.FileField(upload_to='resumes/', null=True, blank=True)

    # Company fields
    company_name = models.CharField(max_length=255, null=True, blank=True)
    website = models.URLField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.user_type})"

class Job(models.Model):
    company = models.ForeignKey(Profile, on_delete=models.CASCADE, limit_choices_to={'user_type': 'company'})
    title = models.CharField(max_length=200)
    description = models.TextField()
    min_cgpa = models.FloatField(default=0.0)
    experience_required = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.company.company_name or self.company.user.username}"

class Application(models.Model):
    STATUS_CHOICES = (('pending','Pending'), ('approved','Approved'), ('rejected','Rejected'))
    student = models.ForeignKey(Profile, on_delete=models.CASCADE, limit_choices_to={'user_type': 'student'})
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'job')

    def __str__(self):
        return f"{self.student.user.username} -> {self.job.title} ({self.status})"
