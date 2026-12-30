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

from json import dumps, loads
from web.models import Widget, Choosable, FacetteAssignment, Session, Page
from django.db import models
from typing import List, Dict, Any, Tuple
from django.core.cache import cache
from django.db.models.manager import BaseManager
from web.util import get_interval_string, get_translation
from datetime import timedelta
from django.core.validators import MaxValueValidator, MinValueValidator


class MetaFilterWidgetElement:
    def __init__(self, type: str, name: str, func: str, args: Any):
        self.cell_type = type
        self.cell_name = name
        self.cell_func = func
        self.cell_arg = args

    def __str__(self):
        return f"{self.cell_name} ({self.cell_type}) -> {self.cell_func}"

    def get_func_map(self):
        func_map = {
            "filter_number_gt": self.filter_number_gt,
            "filter_must_match_language": self.filter_must_match_language,
            "filter_archs": self.filter_archs,
            "filter_countries": self.filter_countries,
            "filter_by_update_interval": self.filter_by_update_interval,
            "filter_package_manager": self.filter_package_manager,
        }
        return func_map

    def verify(self):
        if self.cell_func not in self.get_func_map():
            raise Exception(f"Function {self.cell_func} not found")

    def apply_cell_func(
        self,
        obj: Choosable,
        value: List[any],
        session: Session,
    ) -> FacetteAssignment | None:
        if self.cell_func:
            method = self.get_func_map()[self.cell_func]
            return method(obj, value, session)
        return None

    def filter_must_match_language(
        self, obj: Choosable, value: List[str], session: Session
    ) -> FacetteAssignment | None:
        if "LANGUAGES" not in obj.meta:
            return None
        matches = "LANGUAGES" in obj.meta and (
            session.language_code in obj.meta["LANGUAGES"].meta_value
            or obj.meta["LANGUAGES"].meta_value == "__all__"
        )
        result = FacetteAssignment(
            catalogue_id=f"{self.cell_name}_{obj.catalogue_id}",
            description=f"{self.cell_name}-{'matches' if matches else 'does-not-match'}",
            assignment_type=(
                FacetteAssignment.AssignmentType.POSITIVE
                if matches
                else FacetteAssignment.AssignmentType.NEGATIVE
            ),
        )
        return result

    def filter_number_gt(
        self, obj: Choosable, value: List[string], session
    ) -> FacetteAssignment | None:
        if "AGE" not in obj.meta:
            return None
        matches = int(obj.meta["AGE"].years_since) >= int(value[0])
        result = FacetteAssignment(
            catalogue_id=f"{self.cell_name}_{obj.catalogue_id}",
            description=(
                "metafilter-filter-number-gt-matches"
                if matches
                else "metafilter-filter-number-gt-does-not-match"
            ),
            assignment_type=(
                FacetteAssignment.AssignmentType.POSITIVE
                if matches
                else FacetteAssignment.AssignmentType.NEGATIVE
            ),
        )
        return result

    def filter_by_meta(
        self,
        obj: Choosable,
        values: List[string],
        session,
        meta_name: str,
    ):
        """
        Serves as a common base for filter_archs and filter_countries

        See also ADR 0023
        """
        if meta_name.upper() not in obj.meta:
            return None
        matched_value_str = ""
        for arch in values:
            arch_string = str(arch)
            if arch_string in obj.meta[meta_name.upper()].as_list:
                matched_value_str += "," + arch_string
        matched_value_str = matched_value_str.strip(",")
        if matched_value_str != "":
            result = FacetteAssignment(
                catalogue_id=matched_value_str + f"_{obj.catalogue_id}",
                description=f"{meta_name.lower()}-matches",
                assignment_type=FacetteAssignment.AssignmentType.POSITIVE,
            )
            return result

        # as the choosable has a set of meta values, but none matched -> create a negative hit
        result = FacetteAssignment(
            catalogue_id=meta_name + f"_{obj.catalogue_id}",
            description=f"{meta_name.lower()}-does-not-match",
            assignment_type=FacetteAssignment.AssignmentType.NEGATIVE,
        )
        return result

    def filter_countries(
        self, obj: Choosable, value: Any, session
    ) -> FacetteAssignment | None:
        return self.filter_by_meta(obj, value, session, "operational_center")

    def filter_by_update_interval(self, obj: Choosable, values: list[string], session):
        meta_name = "major_update_interval".upper()
        if meta_name not in obj.meta:
            # TODO: NEUTRAL MATCH
            return None

        value = float(values[0])

        meta_value = float(obj.meta[meta_name].meta_value)

        if meta_value < 0:
            return FacetteAssignment(
                catalogue_id=meta_name + f"_{obj.catalogue_id}",
                description="no-fixed-schedule-description",
                assignment_type=(FacetteAssignment.AssignmentType.NEGATIVE),
                sources=[],
            )

        sources = obj.meta[meta_name].meta_sources
        unit = get_translation("major_update_interval_unit", session.language_code)

        is_match = False
        user_wants_rolling = f"{value:.2f}" == f"0.00"
        is_rolling = f"{meta_value:.2f}" == f"0.00"
        description = meta_name if not is_rolling else "rolling-update-interval-match"
        context_argument = (
            f"~{get_interval_string(meta_value, session.language_code, False)}"
            if not is_rolling
            else None
        )

        if user_wants_rolling:
            is_match = f"{meta_value:.2f}" == f"{value:.2f}"
        else:
            is_match = meta_value >= value

        result = FacetteAssignment(
            catalogue_id=meta_name + f"_{obj.catalogue_id}",
            description=description,
            context_argument=context_argument,
            assignment_type=(
                FacetteAssignment.AssignmentType.POSITIVE
                if is_match
                else FacetteAssignment.AssignmentType.NEGATIVE
            ),
            sources=sources,
        )
        return result

    def filter_archs(
        self, obj: Choosable, value: Any, session
    ) -> FacetteAssignment | None:
        return self.filter_by_meta(obj, value, session, "archs")

    def filter_package_manager(
        self, obj: Choosable, value: Any, session
    ) -> FacetteAssignment | None:
        return self.filter_by_meta(obj, value, session, "package_manager")


class MetaFilterWidgetStructure:
    """
    Virtual class. do not persist.
    """

    def __init__(self, raw_input: List, pk):
        self.raw_input = raw_input
        self.structure = []
        self.original_pk = pk

    def parse(self):
        for _, row in enumerate(self.raw_input):
            row_list = []
            for _, cell in enumerate(row):
                cell_content = self.get_cell_content(cell)
                row_list.append(cell_content)
            self.structure.append(row_list)

    def stringify(self):
        return dumps(self.raw_input)

    def get_cell_from_structure(self, key: str) -> MetaFilterWidgetElement | None:
        cache_key = f"meta-widget-structure-{self.original_pk}-key-{key}-cell"
        cached = cache.get(cache_key)
        if cached:
            return cached
        for line in self.structure:
            for cell in line:
                if cell.cell_name == key:
                    cache.set(cache_key, cell)
                    return cell
        return None

    def get_cell_content(self, raw_input: str) -> MetaFilterWidgetElement:
        parts = raw_input.split(".")
        if parts.__len__() < 3:
            raise Exception(f"Cell content not parseable: {raw_input}")
        cell_type = parts[0]
        cell_name = parts[1]
        cell_func = parts[2]
        cell_arg = parts[3] if parts.__len__() > 4 else None
        cell_obj = MetaFilterWidgetElement(cell_type, cell_name, cell_func, cell_arg)
        cell_obj.verify()
        return cell_obj


class MetaFilterWidget(Widget):
    # To keep this simple, this is for now one field instead of an additional nested structure
    structure = models.TextField(default=None, null=True, blank=True)

    @property
    def parsed_structure(self) -> MetaFilterWidgetStructure | None:
        cache_key = f"metafilterwidget-parsed-structure-{self.pk}"
        cached = cache.get(cache_key)
        if cached:
            return cached
        if not self.structure:
            return None
        structure = list(loads(self.structure))
        obj = MetaFilterWidgetStructure(structure, self.pk)
        obj.parse()
        cache.set(cache_key, obj)
        return obj

    def get_assignments_for_meta_values(
        self,
        meta_filter_values,
        choosable: Choosable,
        session: Session,
    ) -> Tuple[FacetteAssignment | None, bool]:
        """
        Get a FacetteAssignment caused by a given choosable by a given meta
        """
        structure = self.parsed_structure
        if not structure:
            return None, False

        stored_value: MetaFilterValue
        for stored_value in meta_filter_values:
            cell_obj: MetaFilterWidgetElement | None = (
                structure.get_cell_from_structure(stored_value.key)
            )
            if cell_obj:
                got, negative_handling_active = stored_value.calculate_assignment(
                    cell_obj, choosable, session
                )
                if got:
                    return got, negative_handling_active
        return None, False


class MetaFilterValue(models.Model):

    session = models.ForeignKey(
        to=Session,
        on_delete=models.CASCADE,
        blank=False,
        null=False,
        related_name="meta_filter_value_session",
    )
    key = models.CharField(null=False, blank=False, max_length=255)
    value = models.CharField(null=False, blank=False, max_length=255)
    page = models.ForeignKey(
        to=Page,
        on_delete=models.CASCADE,
        blank=True,
        default=None,
        null=True,
        related_name="meta_filter_value_page",
    )
    weight = models.IntegerField(
        default=0, validators=[MaxValueValidator(2), MinValueValidator(-2)]
    )
    # See ADR-0035
    negative_handling_active = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"{self.key}: {self.value}"

    def calculate_assignment(
        self,
        cell_obj: MetaFilterWidgetElement,
        choosable: Choosable,
        session: Session,
    ) -> Tuple[FacetteAssignment | None, bool]:
        # As the parameters are somehow unique and identifyable
        # we cache them here together with the choosable used.
        cache_key = f"{self.key}-{self.value}-{self.weight}-{self.negative_handling_active}-{choosable.catalogue_id}"
        cached = cache.get(cache_key)
        if cached:
            return cached, self.negative_handling_active
        values = []
        stored_value_value = self.value
        if "[" in stored_value_value:
            values = loads(self.replace("'", '"'))
        else:
            values = stored_value_value.split(",")
        result: FacetteAssignment | null = cell_obj.apply_cell_func(
            choosable, values, session
        )

        if result:
            result.weight = self.weight
            if (
                result.assignment_type == FacetteAssignment.AssignmentType.NEGATIVE
                and self.negative_handling_active
            ):
                result.assignment_type = FacetteAssignment.AssignmentType.BLOCKING
            cache.set(cache_key, result)
            return result, self.negative_handling_active
        return None, False

    class Meta:
        indexes = [
            models.Index(fields=["session"]),
        ]
