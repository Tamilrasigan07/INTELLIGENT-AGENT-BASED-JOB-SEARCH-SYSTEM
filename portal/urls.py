from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.home, name='home'),

    path('student/register/', views.student_register, name='student_register'),
    path('company/register/', views.company_register, name='company_register'),

    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='home'), name='logout'),

    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('company/dashboard/', views.company_dashboard, name='company_dashboard'),

    path('jobs/create/', views.job_create, name='job_create'),
    path('jobs/<int:job_id>/', views.job_detail, name='job_detail'),
    path('jobs/<int:job_id>/apply/', views.apply_job, name='apply_job'),

    path('applications/my/', views.my_applications, name='my_applications'),
    path('company/jobs/<int:job_id>/applications/', views.view_applications, name='view_applications'),
    path('applications/<int:application_id>/status/<str:new_status>/', views.update_application_status, name='update_application_status'),
]
