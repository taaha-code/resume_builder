from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('api/generate-resume/', views.generate_resume, name='generate_resume'),
    path('api/n8n-callback/', views.n8n_callback, name='n8n_callback'),
    path('api/resume-status/<int:resume_id>/', views.check_resume_status, name='check_resume_status'),
]
