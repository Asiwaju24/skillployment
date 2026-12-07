from django.urls import path
from django.contrib.auth.views import LogoutView

from . import superadmin

urlpatterns = [
    path('login/', superadmin.SuperadminLoginView.as_view(), name='manage_login'),
    path('logout/', LogoutView.as_view(next_page='manage_login'), name='manage_logout'),
    path('', superadmin.dashboard, name='manage_dashboard'),
    path('content/', superadmin.content_hub, name='manage_content'),
    path('settings/', superadmin.site_settings, name='manage_site_settings'),
    path('enrolments/', superadmin.enrolments, name='manage_enrolments'),
    path('payments/', superadmin.payments, name='manage_payments'),
    path('students/', superadmin.students, name='manage_students'),
    path('inbox/', superadmin.inbox, name='manage_inbox'),
    path('subscribers/', superadmin.subscribers, name='manage_subscribers'),
    path('administrators/', superadmin.staff_users, name='manage_staff'),
    path('administrators/add/', superadmin.staff_create, name='manage_staff_create'),
    path('administrators/<int:pk>/edit/', superadmin.staff_edit, name='manage_staff_edit'),
    path('administrators/<int:pk>/toggle/', superadmin.staff_toggle, name='manage_staff_toggle'),
    path('activity/', superadmin.audit_trail, name='manage_audit'),
    path('<slug:slug>/', superadmin.resource_list, name='manage_resource_list'),
    path('<slug:slug>/add/', superadmin.resource_create, name='manage_resource_create'),
    path('<slug:slug>/<int:pk>/edit/', superadmin.resource_edit, name='manage_resource_edit'),
    path('<slug:slug>/<int:pk>/delete/', superadmin.resource_delete, name='manage_resource_delete'),
]
