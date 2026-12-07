"""Forms for the places pages."""

from django import forms

from places.models import Memory, Place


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
