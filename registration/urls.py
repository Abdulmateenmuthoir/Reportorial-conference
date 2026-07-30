from django.urls import path

from . import views

app_name = 'registration'

urlpatterns = [
    path('', views.register, name='register'),
    path('ticket/<uuid:ticket_uid>/', views.ticket, name='ticket'),
    path('check-in/<uuid:ticket_uid>/', views.check_in, name='check_in'),
    path('dashboard/', views.dashboard, name='dashboard'),
]
