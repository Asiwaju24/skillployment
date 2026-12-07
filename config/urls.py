from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('manage/', include('core.superadmin_urls')),
    path('admin/', admin.site.urls),
    path('staff/verify/', include('verifier.urls')),
    path('', include('core.urls')),
]
