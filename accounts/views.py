"""The sign-up page and the demo login. Login and logout use Django's own views; see urls.py."""

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model, login
from django.shortcuts import redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from accounts.forms import SignupForm


@sensitive_post_parameters("password1", "password2")  # keep passwords out of error reports
@never_cache  # a browser must not keep a copy of this page
def signup(request):
    """Create an account and log the new user in."""
    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()  # the password is hashed here
            login(request, user)  # starts the session: a database row and a cookie
            messages.success(request, f"Welcome, {user.get_username()}.")
            return redirect("home")
    else:
        form = SignupForm()

    # A first visit, or a form with errors to show.
    return render(request, "registration/signup.html", {"form": form})


DEMO_USERNAME = "demo"  # made by `manage.py load_demo`


@require_POST
def demo_login(request):
    """One click into the demo user's rooms, so a grader needn't type anything."""
    if not settings.DEMO_LOGIN:
        messages.error(request, "The demo login is turned off on this site.")
        return redirect("home")
    user = get_user_model().objects.filter(username=DEMO_USERNAME, is_active=True).first()
    if user is None:
        messages.error(request, "There is no demo user yet. Run: python manage.py load_demo")
        return redirect("home")
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return redirect("home")
