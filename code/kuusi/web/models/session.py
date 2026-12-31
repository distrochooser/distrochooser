"""
distrochooser
Copyright (C) 2014-2026 Christoph Müller <distrochooser@chmr.eu>

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.
"""

from __future__ import annotations
from uuid import uuid4

from django.db import models
from django.utils import timezone
from django.core.cache import cache

from kuusi.settings import RTL_LANGUAGES, PREVIOUS_VERSION_PREFIX

from sqids import Sqids
from time import time
from random import randint
from os import environ
from web.models.choosable import Choosable
from user_agents import parse


def get_session_result_id() -> str:
    sqids = Sqids()
    seed = int(time())
    random_component = randint(0, 100000)
    id = sqids.encode([seed, random_component])
    # Add a prefix to the ID itself, to allow redirection
    return PREVIOUS_VERSION_PREFIX + id


class Session(models.Model):
    started = models.DateTimeField(default=timezone.now, null=False, blank=False)
    user_agent = models.CharField(default=None, null=True, blank=True, max_length=255)
    is_bot = models.BooleanField(default=False)
    result_id = models.CharField(
        default=get_session_result_id, max_length=36, null=False, blank=False
    )
    version = models.ForeignKey(
        to="SessionVersion",
        on_delete=models.SET_NULL,
        null=True,
        default=None,
        blank=True,
        related_name="session_version",
    )
    session_origin = models.ForeignKey(
        to="Session",
        on_delete=models.SET_NULL,
        null=True,
        default=None,
        blank=True,
        related_name="session_sessionorigin",
    )

    class EntryPointChoice(models.TextChoices):
        STARTPAGE = "STARTPAGE", "Start"
        ABOUT = "ABOUT", "About"
        CONTACT = "CONTACT", "Contact"
        PRIVACY = "PRIVACY", "Privacy"
        OUTGOING = "OUTGOING", "Outgoing link"
        UNKNOWN = "UNKNOWN", "Unknown"
        GLOSSARY = "GLOSSARY", "GLOSSARY"
        FEEDBACK = "FEEDBACK", "FEEDBACK"

    entry_point = models.CharField(
        max_length=10,
        choices=EntryPointChoice.choices,
        default=None,
        null=True,
        blank=True,
    )
    referrer = models.TextField(blank=True, default=None, null=True)
    # This is set at the time when a result is received
    # Crawler like sessions won't be acknowledged automatically
    is_ack = models.BooleanField(default=False)
    # A date time shall help to identify stay times for users
    ack_date_time = models.DateTimeField(default=None, null=True, blank=True)

    language_code = models.CharField(
        max_length=10, default="en", null=False, blank=False
    )

    # to mark session imported from previous versions
    imported_from_session = models.CharField(
        max_length=10, default=None, null=True, blank=True, unique=True
    )
    import_date_time = models.DateTimeField(default=None, blank=True, null=True)
    # See ADR-0034
    is_container_visible = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(fields=["imported_from_session"]),
            models.Index(fields=["id"]),
            models.Index(fields=["result_id"]),
        ]

    """
    DEPRECATIONS
    def get_meta_value(self, key: str) -> str | None:
        matches = SessionMeta.objects.filter(session=self, meta_key=key)
        if matches.count() < 1:
            return None
        match: SessionMeta = matches[0]
        return match.meta_value
    """

    def __str__(self) -> str:
        return f"{self.result_id}"

    @property
    def is_rtl(self):
        return self.language_code in RTL_LANGUAGES

    @property
    def duration_str(self):
        if not self.is_ack or not self.ack_date_time:
            return "No duration"
        duration = self.ack_date_time - self.started
        return str(duration)

    def get(result_id: str) -> Session | None:
        """
        Abstraction layer to allow access to Session objects

        Will use the Django cache as primar source, if not cached, return the live object.

        If the live object is returned, it will be cached.
        """
        cache_key = f"session-{result_id}"
        cached = cache.get(cache_key)
        if cached:
            return cached
        # To allow easier local debugging, we use .filter() instead of .get()
        non_cached = Session.objects.filter(result_id=result_id).first()

        # If for any reasons there is no session with this ID, bail out
        if not non_cached:
            return None
        non_cached.cache()
        return non_cached

    def cache(self):
        """
        Put the object into Django's cache
        """
        cache_key = f"session-{self.result_id}"
        cache.delete(cache_key)
        cache.set(cache_key, self)

    def save(self, **kwargs):
        # Let the session store it's bot flag on save
        # If it fails, we just ignore it.
        try:
            user_agent_parsed = parse(self.user_agent)
            self.is_bot = user_agent_parsed.is_bot
        except:
            pass
        super().save(**kwargs)
        self.cache()

    def acknowledge(
        self,
        list_length: int,
        list_length_positive: int,
        facettes_count: int,
        prepare_duration: float,
        choosable_loop_duration: float,
        meta_values_loop_duration: float,
        scoring_loop_duration: float,
        serialize_duration: float,
    ):
        self.is_ack = True
        self.ack_date_time = timezone.now()
        self.save()

        duration = self.ack_date_time - self.started
        # See ADR-0043
        stat_result = SessionResult(
            session=self,
            list_length=list_length,
            list_length_positive=list_length_positive,
            facettes_count=facettes_count,
            duration=duration,
            prepare_duration=prepare_duration,
            choosable_loop_duration=choosable_loop_duration,
            meta_values_loop_duration=meta_values_loop_duration,
            scoring_loop_duration=scoring_loop_duration,
            serialize_duration=serialize_duration,
        )
        stat_result.save()


class SessionMeta(models.Model):
    session = models.ForeignKey(
        to="Session",
        on_delete=models.SET_NULL,
        null=True,
        default=None,
        blank=True,
        related_name="sessionmeta_session",
    )
    meta_key = models.CharField(max_length=30, null=False, blank=False)
    meta_value = models.CharField(max_length=30, null=False, blank=False)

    def __str__(self) -> str:
        return f"{self.session}: {self.meta_key} -> {self.meta_value}"


class SessionResult(models.Model):
    created = models.DateTimeField(default=timezone.now, null=False, blank=False)
    session = models.ForeignKey(
        to="Session",
        on_delete=models.SET_NULL,
        null=True,
        default=None,
        blank=True,
        related_name="sessionresult_session",
    )
    duration = models.DurationField(blank=False, null=False)
    list_length = models.IntegerField(default=0, blank=False, null=False)
    list_length_positive = models.IntegerField(default=0, blank=False, null=False)
    facettes_count = models.IntegerField(default=0, blank=False, null=False)

    # statistics for calculation troubleshooting
    prepare_duration = models.FloatField(default=0.0)
    choosable_loop_duration = models.FloatField(default=0.0)
    serialize_duration = models.FloatField(default=0.0)
    scoring_loop_duration = models.FloatField(default=0.0)
    meta_values_loop_duration = models.FloatField(default=0.0)
