"""Addresses for the places pages. The JSON API is in places/api_urls.py."""

from django.urls import path

from places import landing_room, views

urlpatterns = [
    path("", views.home, name="home"),
    path("places/new/", views.place_create, name="place_create"),
    path("places/<int:pk>/", views.place_detail, name="place_detail"),
    path("places/<int:pk>/rename/", views.place_rename, name="place_rename"),
    path("places/<int:pk>/data/", views.place_data, name="place_data"),
    path("places/<int:pk>/delete/", views.place_delete, name="place_delete"),
    path("places/<int:pk>/versions/add/", views.version_add, name="version_add"),
    path("versions/<int:pk>/", views.version_detail, name="version_detail"),
    path("versions/<int:pk>/delete/", views.version_delete, name="version_delete"),
    path("versions/<int:pk>/memories/add/", views.memory_add, name="memory_add"),
    path("jobs/<int:pk>/", views.job_detail, name="job_detail"),
    path("try-these/<str:name>", views.try_these_image, name="try_these_image"),
    path("landing-room/room.json", landing_room.manifest, name="landing_room_manifest"),
    path("landing-room/files/<path:path>", landing_room.file, name="landing_room_file"),
    path("memories/<int:pk>/edit/", views.memory_edit, name="memory_edit"),
    path("memories/<int:pk>/delete/", views.memory_delete, name="memory_delete"),
    path("memories/<int:pk>/place/<int:version_pk>/", views.memory_place_by_hand, name="memory_place_by_hand"),
    path("memories/<int:pk>/image/", views.memory_image, name="memory_image"),
    path("memories/<int:pk>/video/", views.memory_video, name="memory_video"),
    path("memories/<int:pk>/clip/", views.video_detail, name="video_detail"),
    path("versions/<int:pk>/things/<slug:thing_id>/closeups/", views.closeup_add, name="closeup_add"),
]
