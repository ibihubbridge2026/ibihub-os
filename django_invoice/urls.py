from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('apps.documents.urls')),
    path('partners/', include('apps.partners.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_title = 'ibihub Bridge OS'
admin.site.site_header = 'ibihub Bridge OS'
admin.site.index_title = 'Administration'
