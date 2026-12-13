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

from django.db import models
from django.utils.timezone import now


# See ADR-0036
class Violation(models.Model):
    created = models.DateTimeField(default=now, null=False, blank=False)
    user_agent = models.CharField(blank=False, null=False, max_length=500)
    reason = models.CharField(blank=False, null=False, max_length=500)
    more_context = models.CharField(blank=True, null=True, default=None, max_length=500)
    hits = models.IntegerField(default=0, blank=False, null=False)
    last_hit = models.DateTimeField(default=None, blank=True, null=True)
    valid_until = models.DateField(default=None, blank=True, null=True)
    invalidated = models.BooleanField(default=False)

    # The Rest endpoint of session will derive the status code from
    # any ViolationAction starting with "FAIL", so FAIL_123 -> 123
    class ViolationAction(models.TextChoices):
        FAIL_509 = "FAIL_509", "509 - Bandwidth Limit Exceeded"
        FAIL_405 = "FAIL_405", "405 - Method not allowed"
        FAIL_451 = "FAIL_451", "451 - Unavailable for legal reasons"
        FAIL_429 = "FAIL_429", "429 - Too many requests"
        MONITOR = "MONITOR", "Monitor only"

    action = models.CharField(
        max_length=20,
        choices=ViolationAction.choices,
        null=False,
        blank=False,
        default=ViolationAction.MONITOR,
    )

    class Meta:
        indexes = [
            models.Index(fields=["user_agent", "invalidated"]),
        ]
