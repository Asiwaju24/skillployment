from django.urls import path
from django.views.generic import RedirectView

from . import views
from .legal import PRIVACY, TERMS

urlpatterns = [
    path('favicon.ico', RedirectView.as_view(url='/static/images/favicon.svg', permanent=True)),
    path('', views.home, name='home'),
    path('courses/', views.courses, name='courses'),
    path('courses/<slug:slug>/', views.course_detail, name='course_detail'),
    path('fees/', views.fees, name='fees'),
    path('about/', views.about, name='about'),
    path('instructors/', views.team, name='team'),
    path('news/', views.news, name='news'),
    path('news/<int:pk>/', views.news_detail, name='news_detail'),
    path('contact/', views.contact, name='contact'),
    path('enrol/', views.enrol, name='enrol'),
    path('payment/', views.payment_status, name='payment_status'),
    path('privacy/', views.legal('Privacy policy', PRIVACY), name='privacy'),
    path('terms/', views.legal('Terms of enrolment', TERMS), name='terms'),
    path('subscribe/', views.subscribe, name='subscribe'),
    path('paystack/webhook/', views.webhook, name='webhook'),
]
