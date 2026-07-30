from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('login/', views.DashboardLoginView.as_view(), name='login'),
    path('logout/', views.DashboardLogoutView.as_view(), name='logout'),

    path('', views.overview, name='overview'),

    path('verify/', views.verification_queue, name='verify'),
    path('verify/confirm-selected/', views.bulk_confirm, name='bulk_confirm'),

    path('registrations/', views.registrations, name='registrations'),
    path('registrations/<int:pk>/', views.registration_detail, name='registration_detail'),
    path('registrations/resend-failed/', views.resend_failed, name='resend_failed'),

    path('check-in/', views.check_in_station, name='check_in_station'),

    path('gallery/upload/', views.gallery_upload, name='gallery_upload'),

    path('messages/', views.contact_messages, name='messages'),
    path('subscribers/', views.subscribers, name='subscribers'),

    # Generic content CRUD, driven by dashboard/registry.py.
    path('content/<slug:slug>/', views.content_list, name='content_list'),
    path('content/<slug:slug>/new/', views.content_form, name='content_create'),
    path('content/<slug:slug>/<int:pk>/', views.content_form, name='content_edit'),
    path('content/<slug:slug>/<int:pk>/delete/', views.content_delete, name='content_delete'),
]
