from functools import wraps

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


class RoleRequiredMixin(LoginRequiredMixin):
    """Non connecté -> page de connexion ; rôle non autorisé -> 403."""

    allowed_roles = None  # None = tout utilisateur connecté

    def dispatch(self, request, *args, **kwargs):
        if (
            request.user.is_authenticated
            and self.allowed_roles
            and request.user.role not in self.allowed_roles
        ):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


def role_required(*roles):
    """Décorateur équivalent pour les vues fonctions."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return login_required(wrapper)

    return decorator
