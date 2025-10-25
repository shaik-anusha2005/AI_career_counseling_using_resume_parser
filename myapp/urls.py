from django.urls import path
from myapp import views

urlpatterns = [
    path('', views.loginpage, name='login'),
    path('register/', views.registerpage, name='register'),
    path('logout/', views.logoutpage, name='logout'),

    path('home/', views.homepage, name='home'),
    path('recommendations/', views.recommendations_view, name='recommendations'),

    # Export options
    path('export/csv/', views.export_csv, name='export_csv'),         # All resumes CSV
    path('export/pdf/', views.export_pdf, name='export_pdf'),         # All resumes PDF
    path('resume/<int:resume_id>/pdf/', views.export_resume_pdf, name='export_resume_pdf'),  # Per resume PDF
]
