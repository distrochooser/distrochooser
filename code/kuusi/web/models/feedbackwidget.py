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
from web.models import Widget, Session


class FeedbackWidget(Widget):
    pass


class GivenFeedback(models.Model):
    session = models.ForeignKey(
        to=Session,
        on_delete=models.CASCADE,
        blank=False,
        null=False,
        related_name="givenfeedback_session",
    )
    text = models.TextField(blank=False, null=False)
    import_date_time = models.DateTimeField(default=None, blank=True, null=True)
    is_bug = models.BooleanField(default=False)
    is_imported = models.BooleanField(default=False)
    can_be_shared = models.BooleanField(default=False)
    is_public = models.BooleanField(default=False)
    feedback = models.TextField(
        blank=True,
        null=True,
        default=None,
    )

    def __str__(self) -> str:
        return self.text
