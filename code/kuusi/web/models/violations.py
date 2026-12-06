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

    class Meta:
        indexes = [
            models.Index(fields=["user_agent", "invalidated"]),
        ]
