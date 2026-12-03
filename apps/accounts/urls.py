from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from apps.core.views import make_crud

from .models import Role
from .forms import LoginForm, UserCreateForm, UserUpdateForm
from .models import User

app_name = "accounts"

GENERIC = "registration/generic.html"

urlpatterns = [
    path("connexion/", auth_views.LoginView.as_view(
        authentication_form=LoginForm, redirect_authenticated_user=True), name="login"),
    path("deconnexion/", auth_views.LogoutView.as_view(), name="logout"),
    path("mot-de-passe/oublie/", auth_views.PasswordResetView.as_view(
        template_name=GENERIC, email_template_name="registration/password_reset_email.html",
        success_url=reverse_lazy("accounts:password_reset_done"),
        extra_context={"title": "Réinitialiser le mot de passe", "button": "Envoyer le lien",
                       "intro": "Indiquez votre adresse e-mail : nous vous enverrons un lien."}),
        name="password_reset"),
    path("mot-de-passe/envoye/", auth_views.PasswordResetDoneView.as_view(
        template_name=GENERIC, extra_context={"title": "E-mail envoyé",
        "message": "Si un compte correspond à cette adresse, un e-mail vient d'être envoyé."}),
        name="password_reset_done"),
    path("mot-de-passe/confirmer/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(
        template_name=GENERIC, success_url=reverse_lazy("accounts:password_reset_complete"),
        extra_context={"title": "Nouveau mot de passe", "button": "Enregistrer"}),
        name="password_reset_confirm"),
    path("mot-de-passe/termine/", auth_views.PasswordResetCompleteView.as_view(
        template_name=GENERIC, extra_context={"title": "Mot de passe modifié",
        "message": "Votre mot de passe a été mis à jour."}),
        name="password_reset_complete"),
]

urlpatterns += make_crud(
    User, UserCreateForm, update_form_class=UserUpdateForm, app="accounts", base="user",
    slug="utilisateurs", read_roles=(Role.ADMIN,), title="Utilisateurs", search_fields=("username", "email", "last_name"),
    columns=(("Identifiant", "username", "username"), ("Nom", "get_full_name"),
             ("E-mail", "email"), ("Rôle", "get_role_display", "role"), ("Actif", "is_active")),
    filters=(("role", "Rôle", "role", [(r, l) for r, l in User._meta.get_field("role").choices]),),
)
