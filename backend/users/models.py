from api.helpers.ids import encode_hashid
from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from helpers.constants import GENDERS

from .managers import UserManager

# Postgres collation, created by a users migration, that ignores case.
CASE_INSENSITIVE_COLLATION = "case_insensitive"


class User(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(_("username"), max_length=100, null=True, blank=True)
    email = models.EmailField(
        _("email address"), unique=True, db_collation=CASE_INSENSITIVE_COLLATION
    )
    full_name = models.CharField(_("full name"), max_length=300, blank=True)
    name = models.CharField(_("name"), max_length=300, blank=True)

    gender = models.CharField(_("gender"), choices=GENDERS, max_length=10, blank=True)
    country = models.CharField(_("country"), max_length=50, blank=True)
    date_birth = models.DateField(_("date of birth"), null=True)
    open_to_recruiting = models.BooleanField(_("open to recruiting"), default=False)
    open_to_newsletter = models.BooleanField(_("open to newsletter"), default=False)

    date_joined = models.DateTimeField(_("date joined"), auto_now_add=True)
    is_active = models.BooleanField(_("active"), default=True)
    is_staff = models.BooleanField(_("is staff"), default=False)

    jwt_auth_id = models.IntegerField(_("jwt auth id"), default=1)

    admin_all_conferences = models.BooleanField(
        _("admin all conferences"), default=False
    )
    admin_conferences = models.ManyToManyField(
        "conferences.Conference", verbose_name=_("admin conferences"), blank=True
    )

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    def __str__(self):
        return f"{self.email} ({self.name or 'No name set'})"

    def user_hashid(self):
        return encode_hashid(self.id, salt=settings.USER_ID_HASH_SALT, min_length=6)

    def get_short_name(self):
        return self.email

    @property
    def fullname(self):
        return self.full_name

    @property
    def display_name(self):
        return self.full_name or self.name
