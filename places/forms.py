"""Forms for the places pages."""

from django import forms
from django.conf import settings

from places.models import Memory, Place
from places.validators import validate_memory_video, validate_photo, validate_video


class PlaceForm(forms.ModelForm):
    class Meta:
        model = Place
        fields = ["name"]
        labels = {"name": "Name of the room"}

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise forms.ValidationError("Give the room a name.")
        return name


class MemoryDetailsForm(forms.ModelForm):
    """A memory's title and date: details, never the room itself."""

    class Meta:
        model = Memory
        fields = ["title", "taken_at"]
        labels = {"title": "Title", "taken_at": "When it was taken"}
        help_texts = {"taken_at": "For example 2026-11-30 01:00. Leave empty if you don't know."}


class MemoryUploadForm(forms.Form):
    """A memory photo, or a short video. The AI places it (each sampled frame of a
    video); the person never places it by hand here."""

    photo = forms.FileField(label="Photo", validators=[validate_photo], required=False,
                            help_text="A JPEG, PNG or WebP photo taken in this room.")
    video = forms.FileField(label="Or a short video", validators=[validate_memory_video], required=False)
    title = forms.CharField(label="Title (optional)", max_length=200, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if settings.VIDEO_MEMORIES:
            self.fields["video"].help_text = (
                f"MP4 or MOV, at most {settings.MAX_MEMORY_VIDEO_SECONDS} seconds. "
                f"The AI places about one frame a second (up to {settings.VIDEO_FRAMES_MAX})."
            )
        else:
            del self.fields["video"]

    def clean(self):
        cleaned = super().clean()
        if self.errors:
            return cleaned
        has_video = bool(cleaned.get("video"))
        if cleaned.get("photo") and has_video:
            raise forms.ValidationError("Choose a photo or a video, not both.")
        if not cleaned.get("photo") and not has_video:
            raise forms.ValidationError(
                "Choose a photo or a video." if "video" in self.fields else "Choose a photo.")
        return cleaned


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    """A file field that accepts several files and checks each one."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if not data:
            return []
        files = data if isinstance(data, (list, tuple)) else [data]
        return [super(MultipleFileField, self).clean(item, initial) for item in files]


class CloseupForm(forms.Form):
    """Close-ups of one thing: one video, or a few photos. Nothing to edit."""

    video = forms.FileField(label="A video of it", required=False)
    photos = MultipleFileField(label="Or photos of it", required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["video"].help_text = f"MP4 or MOV, up to {settings.MAX_CLOSEUP_VIDEO_SECONDS} seconds."
        self.fields["photos"].help_text = (
            f"JPEG, PNG or WebP: {settings.CLOSEUP_PHOTOS_MIN} to {settings.CLOSEUP_PHOTOS_MAX} of them on their own, "
            f"or up to {settings.CLOSEUP_WIDE_PHOTOS_MAX} wide shots with a video.")

    def clean_video(self):
        video = self.cleaned_data.get("video")
        if video:
            name = (video.name or "").lower()
            if not name.endswith((".mp4", ".mov")):
                raise forms.ValidationError("Upload an MP4 or MOV video.")
            if video.size > settings.MAX_CLOSEUP_VIDEO_BYTES:
                raise forms.ValidationError(
                    f"This video is too large. The limit is {settings.MAX_CLOSEUP_VIDEO_BYTES // (1024 * 1024)} MB.")
            video.seek(0)
            start = video.read(12)
            video.seek(0)
            if start[4:8] != b"ftyp":
                raise forms.ValidationError("This file is not a video the app can read.")
        return video

    def clean_photos(self):
        photos = self.cleaned_data.get("photos") or []
        if len(photos) > settings.CLOSEUP_PHOTOS_MAX:
            raise forms.ValidationError(f"Add at most {settings.CLOSEUP_PHOTOS_MAX} photos.")
        for photo in photos:
            validate_photo(photo)
        return photos

    def clean(self):
        cleaned = super().clean()
        if self.errors:
            return cleaned
        video, photos = cleaned.get("video"), cleaned.get("photos") or []
        if not video and not photos:
            raise forms.ValidationError("Choose a video or photos.")
        if video and len(photos) > settings.CLOSEUP_WIDE_PHOTOS_MAX:
            self.add_error("photos", f"Add at most {settings.CLOSEUP_WIDE_PHOTOS_MAX} photos with a video.")
        if not video and len(photos) < settings.CLOSEUP_PHOTOS_MIN:
            self.add_error("photos", f"Add at least {settings.CLOSEUP_PHOTOS_MIN} photos, from all round it.")
        return cleaned


class VersionUploadForm(forms.Form):
    """Photos and/or a video of the room as it is now: a new version."""

    label = forms.CharField(label="Name of this version", max_length=160,
                            help_text="For example: 7 Dec 2026, after moving the desk.")
    captured_at = forms.DateField(label="When you took them", required=False,
                                  widget=forms.DateInput(attrs={"type": "date"}))
    photos = MultipleFileField(label="Photos of the room", required=False)
    video = forms.FileField(label="Or a video of the room", required=False, validators=[validate_video],
                            help_text="MP4 or MOV.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["photos"].help_text = (
            f"JPEG, PNG or WebP, up to {settings.MAX_PHOTOS_PER_UPLOAD} at a time. "
            "About 60–80 photos all round the room work best."
        )
        if settings.BUILD_ROOM_LIVE and settings.AI_BACKEND == "modal":
            self.fields["quick"] = forms.BooleanField(
                label="Quick shape only", required=False,
                help_text="A grey, unpainted shape from about 24 of the photos, in about 3 minutes.")

    def clean_photos(self):
        photos = self.cleaned_data.get("photos") or []
        if len(photos) > settings.MAX_PHOTOS_PER_UPLOAD:
            raise forms.ValidationError(f"Add at most {settings.MAX_PHOTOS_PER_UPLOAD} photos at a time.")
        for photo in photos:
            validate_photo(photo)
        return photos

    def clean(self):
        cleaned = super().clean()
        if settings.BUILD_ROOM_LIVE and settings.AI_BACKEND == "modal" and not self.errors:
            if cleaned.get("video") or len(cleaned.get("photos") or []) < 3:
                raise forms.ValidationError("For a live room build, upload at least three photos with camera focal metadata.")
            if cleaned.get("quick") and any(
                    not p.name.lower().endswith((".jpg", ".jpeg")) for p in cleaned.get("photos") or []):
                raise forms.ValidationError("The quick shape takes JPEG photos only.")
        if not self.errors and not cleaned.get("photos") and not cleaned.get("video"):
            raise forms.ValidationError("Add photos or a video of the room.")
        return cleaned
