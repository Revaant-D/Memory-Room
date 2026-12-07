"""Addresses for the JSON API. All of them start with /api/ (see config/urls.py)."""

from django.urls import path

from places import api

urlpatterns = [
    path("places/", api.places_list, name="api_places"),
    path("places/<int:pk>/versions/", api.versions_list, name="api_versions"),
    path("places/<int:pk>/export.json", api.place_export, name="api_export"),
    path("versions/<int:pk>/room.json", api.room_json, name="api_room_json"),
    path("versions/<int:pk>/package/", api.package_file, name="api_package_base"),
    path("versions/<int:pk>/package/<path:path>", api.package_file, name="api_package_file"),
    path("versions/<int:pk>/memories/", api.memory_create, name="api_memory_create"),
    path("jobs/<int:pk>", api.job_detail, name="api_job"),
]
