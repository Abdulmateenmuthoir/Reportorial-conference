"""URL configuration for the COHIC 2026 site."""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

admin.site.site_header = 'COHIC 2026'
admin.site.site_title = 'COHIC 2026'
admin.site.index_title = 'Convention administration'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('dashboard/', include('dashboard.urls')),
    path('register/', include('registration.urls')),
    path('', include('core.urls')),
]

# Media (QR tickets, uploaded photos) is served by Django in every environment.
#
# Normally the web server would handle this, but on cPanel/LiteSpeed every
# request is routed into the Python app, so an unserved /media/ means QR codes
# render broken on ticket pages. Note that django.conf.urls.static.static()
# cannot be used here: it returns an empty list whenever DEBUG is False, which
# is exactly when this is needed. The volume is a few thousand small images
# over one event, which Django handles comfortably. If the site later sits
# behind a server that can serve MEDIA_ROOT directly, remove this and let it.
urlpatterns += [
    re_path(
        r'^%s(?P<path>.*)$' % settings.MEDIA_URL.lstrip('/'),
        serve,
        {'document_root': settings.MEDIA_ROOT},
    ),
]
