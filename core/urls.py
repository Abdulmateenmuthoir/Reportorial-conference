from django.urls import path

from . import views

app_name = 'core'

urlpatterns = [
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('area-unit/', views.unit, name='unit'),
    path('programmes/', views.programmes, name='programmes'),
    path('programmes/<slug:slug>/', views.programme_detail, name='programme_detail'),
    path('schedule/', views.events, name='events'),
    path('gallery/', views.gallery, name='gallery'),
    path('press/', views.blog, name='blog'),
    path('press/<slug:slug>/', views.post_detail, name='post_detail'),
    path('donate/', views.donate, name='donate'),
    path('faq/', views.faq, name='faq'),
    path('contact/', views.contact, name='contact'),
    path('subscribe/', views.subscribe, name='subscribe'),
]
