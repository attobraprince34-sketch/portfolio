"""Vercel build step: prepares the production database. Safe to run on every deployment."""

import os

import django
from django.core.management import call_command


def ensure_admin() -> None:
    from django.contrib.auth import get_user_model
    from django.contrib.auth.password_validation import validate_password

    users = get_user_model().objects
    username = os.environ.get("ADMIN_USERNAME")
    password = os.environ.get("ADMIN_PASSWORD")
    if users.filter(is_superuser=True).exists():
        print("Compte admin déjà présent.")
    elif username and password:
        validate_password(password)
        users.create_superuser(username, password=password)
        print("Compte admin créé.")
    else:
        print("Aucun compte admin : définis ADMIN_USERNAME et ADMIN_PASSWORD puis redéploie.")


if __name__ == "__main__":
    if os.environ.get("VERCEL_ENV", "production") == "production":
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
        django.setup()
        call_command("migrate", interactive=False)
        call_command("seed_portfolio")
        ensure_admin()
