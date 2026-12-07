"""Settings that only a deployed site needs (the hosted demo, B7), read from
the environment. Imported while the settings load: standard library only.
A local run sets none of these and gets none of it."""


def _split(text):
    return [part.strip() for part in (text or "").split(",") if part.strip()]


def allowed_hosts(environ):
    """DJANGO_ALLOWED_HOSTS, plus Render's own host name when running there."""
    hosts = _split(environ.get("DJANGO_ALLOWED_HOSTS"))
    render_host = (environ.get("RENDER_EXTERNAL_HOSTNAME") or "").strip()
    if render_host and render_host not in hosts:
        hosts.append(render_host)
    return hosts


def csrf_trusted_origins(environ):
    """DJANGO_CSRF_TRUSTED_ORIGINS, plus https://<Render's host name> when running there."""
    origins = _split(environ.get("DJANGO_CSRF_TRUSTED_ORIGINS"))
    render_host = (environ.get("RENDER_EXTERNAL_HOSTNAME") or "").strip()
    if render_host and f"https://{render_host}" not in origins:
        origins.append(f"https://{render_host}")
    return origins


def https_settings(environ):
    """Secure cookies, HSTS and HTTPS redirects, only when DJANGO_HTTPS=1 (behind a TLS proxy)."""
    if environ.get("DJANGO_HTTPS", "") != "1":
        return {}
    return {
        "SESSION_COOKIE_SECURE": True,
        "CSRF_COOKIE_SECURE": True,
        "SECURE_PROXY_SSL_HEADER": ("HTTP_X_FORWARDED_PROTO", "https"),
        "SECURE_SSL_REDIRECT": True,
        "SECURE_HSTS_SECONDS": 3600,
    }
