from django.urls import path
from . import views

urlpatterns = [
    path('report/<int:pk>/', views.report_comment,
         name='report_comment'),

    path('dashboard/', views.moderation_dashboard,
         name='moderation_dashboard'),

    path('reports/<int:pk>/', views.report_detail,
         name='report_detail'),

    path('reports/<int:pk>/hide/', views.hide_comment,
         name='hide_comment'),

    path('reports/<int:pk>/reject/', views.reject_report,
         name='reject_report'),
]