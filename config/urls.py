from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('admin/', admin.site.urls),
    path('security/', include('security.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('purchases/', include('purchasing.urls')),
    path('cobros/', include('cobros.urls')),
    path('', include('billing.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)