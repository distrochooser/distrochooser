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

from typing import Dict
from django.db import models
from django.utils.timezone import datetime
from django.utils.translation import gettext_lazy as _
from datetime import datetime
from dateutil.relativedelta import relativedelta
from django.core.cache import cache
from kuusi.settings import LONG_CACHE_TIMEOUT
from django.template.defaultfilters import slugify
from copy import deepcopy
from django.utils import timezone
from django.apps import apps


class Choosable(models.Model):
    """
    Element ot be choosed.

    Must be translated
    """

    catalogue_id = models.CharField(null=True, blank=True, default=None, max_length=255)
    name = models.CharField(
        null=False, blank=False, max_length=120
    )  # the name will be used for results lists mostly
    description = models.CharField(null=True, blank=True, default=None, max_length=120)

    virtual_variant: str | None = None

    @property
    def fg_color(self) -> str:
        return self.meta[ChoosableMeta.MetaName.FG_COLOR].meta_value

    @property
    def bg_color(self) -> str:
        return self.meta[ChoosableMeta.MetaName.BG_COLOR].meta_value

    def __str__(self) -> str:
        return f"{self.name}"

    def clicks_this_month(self) -> int:
        now = timezone.now()
        start_date = now.replace(day=1, hour=0, minute=0, second=0, year=now.year)

        clicks = (
            apps.get_model("web", "Click")
            .objects.filter(choosable=self)
            .filter(clicked__gte=start_date)
        )
        return clicks.count()

    @property
    def is_most_clicked(self) -> bool:
        cache_key = f"choosable-{self.pk}-clicks"
        cached = cache.get(cache_key)
        if cached is not None:  # the cached value is a bool, attention!
            return cached
        top_clicks = -1
        seen_clicks = 0
        top_choosable = None
        choosables = Choosable.objects.all()
        for choosable in choosables:
            choosable_clicks = choosable.clicks_this_month()
            seen_clicks += choosable_clicks
            if choosable_clicks > top_clicks:
                top_clicks = choosable_clicks
                top_choosable = choosable

        if seen_clicks == 0:
            cache.set(cache_key, False, LONG_CACHE_TIMEOUT)
            return False
        # Using ADR-0044 change here
        if not top_choosable:
            cache.set(cache_key, False, LONG_CACHE_TIMEOUT)
            return False
        result = top_choosable.catalogue_id == self.catalogue_id
        cache.set(cache_key, result, LONG_CACHE_TIMEOUT)
        return result

    @property
    def meta(self) -> Dict[str, any]:
        cache_key = f"choosable-{self.pk}-metas"
        cached = False
        if not self.virtual_variant:
            cached = cache.get(cache_key)
        if cached:
            return cached

        meta_objects = ChoosableMeta.objects.filter(
            meta_choosable__id=self.pk
        ).order_by("meta_name")
        result = {}

        meta_object: ChoosableMeta
        for meta_object in meta_objects:
            if self.virtual_variant:
                if (
                    not meta_object.variants
                    or self.virtual_variant in meta_object.variants
                ):
                    result[meta_object.meta_name.upper()] = meta_object
            else:
                result[meta_object.meta_name.upper()] = meta_object
        if not self.virtual_variant:
            cache.set(cache_key, result, LONG_CACHE_TIMEOUT)
        return result

    @property
    def variants(self) -> Dict[str, str]:
        """
        Get the variants of this choosable.
        """
        cache_key = f"choosable-{self.pk}-variants"
        cached = cache.get(cache_key)
        if cached:
            return cached
        meta_objects = ChoosableMeta.objects.filter(
            meta_choosable=self, meta_name=ChoosableMeta.MetaName.VARIANT
        ).order_by("meta_name")
        variants = {}
        for meta in meta_objects:
            if meta.meta_name == ChoosableMeta.MetaName.VARIANT:
                raw_variants = meta.meta_value.split(",")
                for variant in raw_variants:
                    catalogue_id = slugify(variant)
                    variants[catalogue_id] = variant

        cache.set(cache_key, variants, LONG_CACHE_TIMEOUT)
        return variants

    def derive_variants(self) -> List[Choosable]:
        """
        Create a list of choosables to use as variant based on this Choosable
        """
        variants = []
        for key, value in self.variants.items():
            copy = deepcopy(self)
            copy.name = f"{self.name} {value}"
            copy.virtual_variant = key
            copy.catalogue_id = f"{copy.catalogue_id}_{key}"
            variants.append(copy)
        return variants

    def as_toml(self):
        result = ""
        result += f"[choosable.{self.catalogue_id}]\n"
        result += f'name = "{self.name}"\nbg_color = "{self.bg_color}"\nfg_color = "{self.fg_color}"\n'
        return result + "\n"


class ChoosableMeta(models.Model):
    catalogue_id = models.CharField(null=True, blank=True, default=None, max_length=255)
    meta_choosable = models.ForeignKey(
        to=Choosable,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="choosablemeta_choosable",
    )
    # See ADR-0044
    variants = models.CharField(null=True, blank=True, default=None)

    # TODO: Properly fix upper <> lowercase issue
    # TODO: Move this out of the ChooosableMeta itself ot make it more generic
    class MetaName(models.TextChoices):
        CREATED = "AGE", _("AGE")
        OPERATIONAL_CENTER = "OPERATIONAL_CENTER", _("OPERATIONAL_CENTER")
        LICENSES = "LICENSES", _("LICENSES")
        WEBSITE = "WEBSITE", _("WEBSITE")
        LANGUAGES = "LANGUAGES", _("LANGUAGES")
        ARCHS = "ARCHS", _("ARCHS")

        # The update interval values are either
        # -1: no schedule
        # 0: Rolling
        # Positive number: fraction of a year => 0.5 -> 6 month
        MAJOR_UPDATE_INTERVAL = "MAJOR_UPDATE_INTERVAL", _("MAJOR_UPDATE_INTERVAL")
        VARIANT = "VARIANT", _("VARIANT")
        BG_COLOR = "BG_COLOR", _("BG_COLOR")
        FG_COLOR = "FG_COLOR", _("FG_COLOR")
        PACKAGE_MANAGER = "PACKAGE_MANAGER", _("PACKAGE_MANAGER")

    @property
    def meta_type(self) -> str:
        default_type = "hidden"
        map = {
            "AGE": "date",
            "OPERATIONAL_CENTER": "flag",
            "LICENSES": "text",
            "WEBSITE": "link",
        }
        return map[self.meta_name] if self.meta_name in map else default_type

    @property
    def meta_description(self) -> str:
        # used as with as_toml
        map = {
            "AGE": "To provide the age of the distribution, an age can be given. The value shall be in ISO 8601 format, e. g. 2017-10-27",
            "OPERATIONAL_CENTER": "If the choosable is e. g. developed by a company based in a certain country, the value represents an ISO-639-1 code, e. g. 'it' for italy. Comma separate multiple country codes",
            "LANGUAGES": "The list of languages supported by the choosable, comma separated as ISO-639-1 code, e. g. en,de,jp",
            "LICENSES": "A list of licenses used by the project in a SPDX format, e. g. AGPL-3.0-or-later",
            "WEBSITE": "The link to the project. Shall start with http(s)",
            "ARCHS": "Supported cpu architectures",
        }
        return map[self.meta_name]

    @property
    def is_hidden(self) -> bool:
        return self.meta_type == "hidden"

    meta_name = models.CharField(
        max_length=25,
        blank=False,
        null=False,
        choices=MetaName.choices,
        default=MetaName.CREATED,
    )
    meta_value = models.CharField(
        max_length=255, blank=False, null=False, default="A value"
    )
    # Similar to the FacetteAssignment.sources, this contains
    # A set of comma separated links to display in the UI as sources
    meta_sources = models.CharField(
        null=True, blank=True, default=None, max_length=5000
    )

    @property
    def as_list(self):
        return self.meta_value.split(",")

    @property
    def years_since(self):
        now = datetime.now()
        date = datetime.fromisoformat(self.meta_value)
        delta = relativedelta(now, date)
        return delta.years

    def as_toml(self):
        result = ""
        if self.meta_choosable:
            result += f"# {self.meta_description}\n"
            result += f"[[meta]]\n"
            result += f'choosable="{self.meta_choosable.catalogue_id}"\n'
            result += f'meta_name="{self.meta_name.lower()}"\n'
            result += f'meta_value="{self.meta_value}"\n'
        return result + "\n"

    def __str__(self):
        return f"{self.meta_choosable} -> {self.meta_name}: {self.meta_value}"
