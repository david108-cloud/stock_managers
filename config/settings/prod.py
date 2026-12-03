from .base import *  # noqa: F401,F403
from .base import SECRET_KEY

if SECRET_KEY == "dev-insecure-key-change-me":
    raise RuntimeError("Définissez DJANGO_SECRET_KEY en production.")

DEBUG = False
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
