from django.conf import settings
from django.contrib import admin
from django.urls import path

from portfolio import views

urlpatterns = [
    path("", views.home, name="home"),
    path("media/<path:name>", views.stored_file, name="stored-file"),
    path("cv.pdf", views.cv, name="cv"),
    path("robots.txt", views.robots, name="robots"),
    path(settings.ADMIN_PATH, admin.site.urls),
]
