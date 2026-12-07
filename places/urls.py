"""Addresses for the places pages. The JSON API is in places/api_urls.py."""

from django.urls import path

from places import views

urlpatterns = [
    path("", views.home, name="home"),
    path("places/new/", views.place_create, name="place_create"),
    path("places/<int:pk>/", views.place_detail, name="place_detail"),
    path("places/<int:pk>/rename/", views.place_rename, name="place_rename"),
    path("places/<int:pk>/delete/", views.place_delete, name="place_delete"),
    path("versions/<int:pk>/", views.version_detail, name="version_detail"),
    path("memories/<int:pk>/edit/", views.memory_edit, name="memory_edit"),
    path("memories/<int:pk>/delete/", views.memory_delete, name="memory_delete"),
    path("memories/<int:pk>/image/", views.memory_image, name="memory_image"),
]
