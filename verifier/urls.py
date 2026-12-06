from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='verify_home'),
    path('sync/', views.sync, name='verify_sync'),
    path('code/<str:reference>/', views.detail, name='verify_detail'),
    path('code/<str:reference>/recheck/', views.recheck, name='verify_recheck'),
    path('code/<str:reference>/mark/', views.mark, name='verify_mark'),
    path('code/<str:reference>/recover/', views.recover, name='verify_recover'),
]
