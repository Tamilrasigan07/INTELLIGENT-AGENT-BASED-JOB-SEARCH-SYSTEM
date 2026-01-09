from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy
from django.http import HttpResponseForbidden
from django.core.mail import send_mail
from django.conf import settings

from .forms import StudentRegisterForm, CompanyRegisterForm, JobForm
from .models import Profile, Job, Application

def home(request):
    return render(request, 'portal/home.html')

def student_register(request):
    if request.method == 'POST':
        form = StudentRegisterForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']
            user.save()
            # Update or create profile (signal created default)
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.user_type = 'student'
            profile.cgpa = form.cleaned_data['cgpa']
            profile.experience = form.cleaned_data.get('experience', '')
            # handle resume file
            if request.FILES.get('resume'):
                profile.resume = request.FILES['resume']
            profile.save()
            login(request, user)
            messages.success(request, "Student account created and logged in.")
            return redirect('student_dashboard')
    else:
        form = StudentRegisterForm()
    return render(request, 'portal/register_student.html', {'form': form})

def company_register(request):
    if request.method == 'POST':
        form = CompanyRegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.email = form.cleaned_data['email']
            user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.user_type = 'company'
            profile.company_name = form.cleaned_data['company_name']
            profile.website = form.cleaned_data.get('website', '')
            profile.save()
            login(request, user)
            messages.success(request, "Company account created and logged in.")
            return redirect('company_dashboard')
    else:
        form = CompanyRegisterForm()
    return render(request, 'portal/register_company.html', {'form': form})

class CustomLoginView(auth_views.LoginView):
    template_name = 'portal/login.html'
    def get_success_url(self):
        user = self.request.user
        if hasattr(user, 'profile'):
            if user.profile.user_type == 'student':
                return reverse_lazy('student_dashboard')
            elif user.profile.user_type == 'company':
                return reverse_lazy('company_dashboard')
        return super().get_success_url()

@login_required
def student_dashboard(request):
    profile = request.user.profile
    # optionally filter jobs that meet student's cgpa
    if profile.cgpa is not None:
        jobs = Job.objects.filter(min_cgpa__lte=profile.cgpa).order_by('-created_at')
    else:
        jobs = Job.objects.all().order_by('-created_at')
    return render(request, 'portal/student_dashboard.html', {'profile': profile, 'jobs': jobs})

@login_required
def company_dashboard(request):
    profile = request.user.profile
    jobs = Job.objects.filter(company=profile).order_by('-created_at')
    return render(request, 'portal/company_dashboard.html', {'profile': profile, 'jobs': jobs})

@login_required
def job_create(request):
    if request.user.profile.user_type != 'company':
        return HttpResponseForbidden("Only companies can post jobs.")
    if request.method == 'POST':
        form = JobForm(request.POST)
        if form.is_valid():
            job = form.save(commit=False)
            job.company = request.user.profile
            job.save()
            messages.success(request, "Job posted successfully.")
            return redirect('company_dashboard')
    else:
        form = JobForm()
    return render(request, 'portal/job_create.html', {'form': form})

@login_required
def job_detail(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    applied = False
    if request.user.is_authenticated and request.user.profile.user_type == 'student':
        applied = Application.objects.filter(student=request.user.profile, job=job).exists()
    return render(request, 'portal/job_detail.html', {'job': job, 'applied': applied})

@login_required
def apply_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    profile = request.user.profile
    if profile.user_type != 'student':
        return HttpResponseForbidden("Only students can apply.")
    # check CGPA
    if job.min_cgpa and profile.cgpa is not None and profile.cgpa < job.min_cgpa:
        messages.error(request, "Your CGPA does not meet the minimum requirement.")
        return redirect('job_detail', job_id=job.id)
    application, created = Application.objects.get_or_create(student=profile, job=job)
    if created:
        # notify company via SMTP
        try:
            send_mail(
                subject="New Job Application Received",
                message=f"Student {profile.user.username} applied for '{job.title}'.\nEmail: {profile.user.email}",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[job.company.user.email],
                fail_silently=False,
            )
        except Exception as e:
            # do not break flow; just log message for dev
            messages.warning(request, f"Application saved but failed to send email: {e}")
        messages.success(request, "Application submitted.")
    else:
        messages.info(request, "You already applied for this job.")
    return redirect('my_applications')

@login_required
def my_applications(request):
    profile = request.user.profile
    if profile.user_type != 'student':
        return HttpResponseForbidden("Only students can view this page.")
    applications = Application.objects.filter(student=profile).order_by('-applied_at')
    return render(request, 'portal/my_applications.html', {'applications': applications})

@login_required
def view_applications(request, job_id):
    profile = request.user.profile
    if profile.user_type != 'company':
        return HttpResponseForbidden("Only companies can view applications.")
    job = get_object_or_404(Job, id=job_id, company=profile)
    applications = Application.objects.filter(job=job).order_by('-applied_at')
    return render(request, 'portal/view_applications.html', {'job': job, 'applications': applications})

@login_required
def update_application_status(request, application_id, new_status):
    profile = request.user.profile
    if profile.user_type != 'company':
        return HttpResponseForbidden("Only companies can update status.")
    application = get_object_or_404(Application, id=application_id)
    if application.job.company != profile:
        return HttpResponseForbidden("You are not allowed to change this application.")
    if new_status not in ['approved', 'rejected']:
        messages.error(request, "Invalid status.")
        return redirect('view_applications', job_id=application.job.id)
    application.status = new_status
    application.save()
    # notify student
    try:
        send_mail(
            subject=f"Application {new_status.capitalize()} - {application.job.title}",
            message=f"Hello {application.student.user.username},\n\nYour application for '{application.job.title}' has been {new_status}.",
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[application.student.user.email],
            fail_silently=False,
        )
    except Exception as e:
        messages.warning(request, f"Status updated but failed to send email: {e}")
    messages.success(request, f"Application {new_status}. Student notified.")
    return redirect('view_applications', job_id=application.job.id)
