from django.contrib import admin

from places.models import CaptureFile, Job, Memory, Place, Placement, Version


@admin.register(Place)
class PlaceAdmin(admin.ModelAdmin):
    list_display = ["name", "owner", "created"]


@admin.register(Version)
class VersionAdmin(admin.ModelAdmin):
    list_display = ["label", "place", "captured_at", "status", "package_dir"]
    list_filter = ["status", "source"]


@admin.register(Memory)
class MemoryAdmin(admin.ModelAdmin):
    list_display = ["__str__", "place", "kind", "taken_at"]
    list_filter = ["kind"]


@admin.register(Placement)
class PlacementAdmin(admin.ModelAdmin):
    list_display = ["memory", "version", "status", "placed_by"]
    list_filter = ["status", "placed_by"]


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ["__str__", "version", "backend", "status", "error_code", "created"]
    list_filter = ["kind", "status", "backend"]


admin.site.register(CaptureFile)
