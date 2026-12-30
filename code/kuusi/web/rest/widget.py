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

from collections import OrderedDict
from json import loads
from typing import Any, Dict, List, Tuple
import pycountry
from django.core.cache import cache
from django.utils import timezone
from django.db.models import Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    PolymorphicProxySerializer,
    extend_schema,
    extend_schema_field,
)
from kuusi.settings import WEIGHT_MAP, SCORE_MAP
from rest_framework import serializers, status
from rest_framework.fields import CharField
from rest_framework.mixins import ListModelMixin
from rest_framework.response import Response
from rest_framework.serializers import ListSerializer
from rest_framework.utils.serializer_helpers import ReturnDict, ReturnList
from rest_framework.viewsets import GenericViewSet
from web.models import (
    Choosable,
    Facette,
    FacetteAssignment,
    FacetteRadioSelectionWidget,
    FacetteSelection,
    FacetteSelectionWidget,
    FeedbackWidget,
    HTMLWidget,
    MetaFilterValue,
    MetaFilterWidget,
    NavigationWidget,
    Page,
    SessionResult,
    ResultListWidget,
    ResultShareWidget,
    Session,
    OldVersionWidget,
    SessionVersion,
    SessionVersionWidget,
    Widget,
    ChoosableMeta,
    ResultListFilterConfigWidget,
)
from web.rest.choosable import CHOOSABLE_SERIALIZER_BASE_FIELDS, ChoosableSerializer
from web.rest.facette import FacetteAssignmentSerializer, FacetteSerializer
from web.rest.session import SessionVersionSerializer
from web.util import get_translation, get_interval_string
from copy import deepcopy
import importlib
from kuusi.settings import LONG_CACHE_TIMEOUT
from time import time

WIDGET_SERIALIZER_BASE_FIELDS = (
    "id",
    "catalogue_id",
    "row",
    "col",
    "width",
    "pages",
    "widget_type",
    "not_in_versions",
)


# Note: ALL serializers must follow the name of the to be serialized widget, e.g.:
# SampleWidget -> SampleWidgetSerializer
# FooWidget -> FooWidgetSerializer
# E. g. selections needed facettes, question texts, hints ....
class WidgetSerializer(serializers.ModelSerializer):
    widget_type = serializers.SerializerMethodField()

    class Meta:
        model = Widget
        fields = WIDGET_SERIALIZER_BASE_FIELDS

    def get_widget_type(self, obj):
        return obj.widget_type


class HTMLWidgetSerializer(WidgetSerializer):
    widget_type = serializers.SerializerMethodField()

    class Meta:
        model = HTMLWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS + ("template",)


class OldVersionWidgetSerializer(WidgetSerializer):
    widget_type = serializers.SerializerMethodField()

    class Meta:
        model = OldVersionWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS


class ResultListFilterConfigWidgetSerializer(WidgetSerializer):
    widget_type = serializers.SerializerMethodField()

    class Meta:
        model = ResultListFilterConfigWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS


class WithFacetteWidgetSerializer(WidgetSerializer):
    facettes = serializers.SerializerMethodField()

    @extend_schema_field(field=FacetteSerializer(many=True))
    def get_facettes(
        self, obj: FacetteSelectionWidget
    ) -> ReturnList | ReturnDict | Any:
        facettes = Facette.objects.filter(topic=obj.topic).order_by("order")

        serializer = FacetteSerializer(facettes, many=True)
        serializer.context["session"] = self.context["session"]
        return serializer.data


class FacetteSelectionWidgetSerializer(WithFacetteWidgetSerializer):

    class Meta:
        model = FacetteSelectionWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS + ("topic", "facettes")


class FacetteRadioSelectionWidgetSerializer(WithFacetteWidgetSerializer):

    class Meta:
        model = FacetteRadioSelectionWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS + ("topic", "facettes")


class MetaFilterWidgetSerializer(WidgetSerializer):
    structure = serializers.SerializerMethodField()
    options = serializers.SerializerMethodField()

    class Meta:
        model = MetaFilterWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS + (
            "structure",
            "options",
        )

    @extend_schema_field(field=ListSerializer(child=ListSerializer(child=CharField())))
    def get_structure(self, obj: MetaFilterWidget) -> List[str]:
        if not obj.structure:
            return []
        return list(loads(obj.structure))

    def _translate_countries(self, country: str) -> str:
        got = pycountry.countries.get(alpha_2=country)
        if got:
            return f"{got.name} {got.flag}"
        return country

    def _get_option_values(
        self, metas, option_names: dict[str, str], key: str
    ) -> dict[str, str]:
        values_raw = list(metas.values_list("meta_value", flat=True))
        result = {}
        for meta_value in values_raw:
            meta_value_as_list = meta_value.split(",")
            for element in meta_value_as_list:
                if element not in result:
                    name = (
                        option_names[key](element) if key in option_names else element
                    )
                    result[element] = name

        result = dict(sorted(result.items(), key=lambda x: x[1]))
        return result

    def _get_interval_values(
        self, metas, option_names: dict[str, str], key: str
    ) -> dict[str, int]:
        values_raw = list(metas.values_list("meta_value", flat=True))
        values_raw = list(set(values_raw))  # get rid of duplicates
        values_raw.sort(reverse=True)
        options = {}
        for value in values_raw:
            # we don't want the entries with non-fixed schedule
            if "-" not in value:
                text = ""
                if f"{float(value):.2f}" == f"0.00":
                    text = "rolling"
                else:
                    text = get_interval_string(float(value), None)
                options[value] = text
        return options

    def get_options(self, obj: MetaFilterWidget) -> Dict[str, Dict[str, str]]:
        option_keys = {
            "archs": ChoosableMeta.MetaName.ARCHS,
            "countries": ChoosableMeta.MetaName.OPERATIONAL_CENTER,
            "major_update_interval": ChoosableMeta.MetaName.MAJOR_UPDATE_INTERVAL,
            "package_manager": ChoosableMeta.MetaName.PACKAGE_MANAGER,
        }
        option_values = {
            "archs": self._get_option_values,
            "countries": self._get_option_values,
            "major_update_interval": self._get_interval_values,
            "package_manager": self._get_option_values,
        }

        option_names = {"countries": self._translate_countries}
        results = {}
        for key, value in option_keys.items():
            metas = ChoosableMeta.objects.filter(meta_name=value)
            result = option_values[key](metas, option_names, key)
            results[key] = result
        return results


class SessionVersionWidgetSerializer(WidgetSerializer):
    versions = serializers.SerializerMethodField()

    class Meta:
        model = SessionVersionWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS + ("versions",)

    @extend_schema_field(field=SessionVersionSerializer(many=True))
    def get_versions(self, obj: SessionVersionWidget) -> ReturnList | ReturnDict | Any:
        serializer = SessionVersionSerializer(SessionVersion.objects.all(), many=True)

        serializer.context["session"] = self.context["session"]
        return serializer.data


class NavigationWidgetSerializer(WidgetSerializer):

    class Meta:
        model = NavigationWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS


class ResultShareWidgetSerializer(WidgetSerializer):

    class Meta:
        model = ResultShareWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS


class FeedbackWidgetSerializer(WidgetSerializer):

    class Meta:
        model = FeedbackWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS


class RankedChoosableSerializer(ChoosableSerializer):
    rank = serializers.SerializerMethodField()
    assignments = serializers.SerializerMethodField()
    negative_handling_active = serializers.SerializerMethodField()

    class Meta:
        model = Choosable
        fields = CHOOSABLE_SERIALIZER_BASE_FIELDS + (
            "rank",
            "assignments",
            "negative_handling_active",
        )

    def get_rank(self, obj: Choosable) -> int:
        return (
            self.context["score_map"][obj.catalogue_id]["SCORE"]
            if obj.catalogue_id in self.context["score_map"]
            else 999999999
        )

    def get_negative_handling_active(self, obj: Choosable) -> list[str]:
        return (
            self.context["negative_handling_active"][obj.catalogue_id]
            if obj.catalogue_id in self.context["score_map"]
            else []
        )

    """
    DEPRECATED
    def get_description(self, obj: Choosable) -> str:
        session = self.context["session"]
        return get_translation(f"{obj.catalogue_id}-description", session.language_code)
    """

    @extend_schema_field(field=FacetteAssignmentSerializer(many=True))
    def get_assignments(self, obj: Choosable) -> ReturnList | ReturnDict | Any:
        # A choosable _might_ not have any assingments -> overrule
        # Do not serialize if there is nothing to serialize
        if obj.catalogue_id not in self.context["assignments"]:
            return []
        serializer = FacetteAssignmentSerializer(
            self.context["assignments"][obj.catalogue_id],
            many=True,
        )
        serializer.context["session"] = self.context["session"]
        serializer.context["weight_map"] = self.context["weight_map"]
        return serializer.data


class ResultListWidgetSerializer(WidgetSerializer):
    choosables = serializers.SerializerMethodField()

    class Meta:
        model = ResultListWidget
        fields = WIDGET_SERIALIZER_BASE_FIELDS + ("choosables",)

    def get_choosables_with_variants(self) -> List[Choosable]:
        """
        Abstraction layer to allow access to Session objects

        Will use the Django cache as primary source, if not cached, return the live object.
        """
        cache_key = f"varianted-choosables"
        cached = cache.get(cache_key)
        if cached:
            return cached
        choosables = Choosable.objects.all().order_by("name")

        varianted_choosables = []
        for choosable in choosables:
            if choosable.variants != {}:
                variants = choosable.derive_variants()
                for variant in variants:
                    varianted_choosables.append(variant)
            else:
                varianted_choosables.append(choosable)

        cache.set(cache_key, varianted_choosables, LONG_CACHE_TIMEOUT)
        return varianted_choosables

    @extend_schema_field(field=RankedChoosableSerializer(many=True))
    def get_choosables(self, obj: ResultListWidget) -> ReturnList | Any | ReturnDict:
        session: Session = self.context["session"]
        start = time()

        meta_filter_widgets = MetaFilterWidget.objects.all()
        selections = FacetteSelection.objects.filter(session=session)
        stored_meta_filter_values = MetaFilterValue.objects.filter(session=session)
        has_meta_values = stored_meta_filter_values.count() > 0
        selected_facettes = selections.values_list("facette", flat=True)
        assignments = FacetteAssignment.objects.filter(
            Q(facettes__in=selected_facettes)
        )
        prepare = time()

        assignments_results = {}
        assignments_weight_map = {}
        score_map = {}
        negative_handling_active = {}
        results = []

        choosable_count_with_at_least_one_assignment = 0
        choosable_count_with_at_least_one_positive_assignment = 0

        choosables = self.get_choosables_with_variants()

        # what assignments are actually used within the user selections?
        # Needed to get the weight informations later without iterating all again
        user_selected_assignments = {}
        for assignment in assignments:
            selection_matches = selections.filter(
                facette=assignment.facettes.first(),
            )
            if selection_matches.exists():
                if assignment.pk not in user_selected_assignments:
                    user_selected_assignments[assignment.pk] = []
                user_selected_assignments[assignment.pk].append(
                    selection_matches.first()
                )

        choosable_loop = time()
        for choosable in choosables:
            if choosable.catalogue_id not in assignments_results:
                assignments_results[choosable.catalogue_id] = []
                negative_handling_active[choosable.catalogue_id] = []
            # Step 1: Get Assignments from given Facettes

            choosable_assignments = assignments.filter(choosables__in=[choosable])
            for assignment in choosable_assignments:
                # Only continue for assignments _actually_ selected by the users
                # as the assignments mapped by the choosable myight not be selected at all
                if assignment.pk in user_selected_assignments:
                    is_variant_specific = assignment.variants is not None
                    ignore_assignment = False
                    if is_variant_specific and choosable.virtual_variant is None:
                        ignore_assignment = True
                    if (
                        is_variant_specific
                        and choosable.virtual_variant
                        and choosable.virtual_variant not in assignment.variants
                    ):
                        ignore_assignment = True
                    # Make sure that there is not a assignments twice in the list per choosable
                    # But only if not already ignored
                    is_already_seen = False
                    if not ignore_assignment:
                        is_already_seen = (
                            len(
                                list(
                                    filter(
                                        lambda a: a.assignment_type
                                        == assignment.assignment_type
                                        and a.description == assignment.description,
                                        assignments_results[choosable.catalogue_id],
                                    )
                                )
                            )
                            != 0
                        )
                    # Only continue for assignments a) not ignored and b) not already in the list
                    if not ignore_assignment and not is_already_seen:
                        # FIXME: The facettes must be at some point converted to a many to one field
                        # FIXME: Check if issue for assignments with multiple matches
                        # Even as the user selected a facette that does not mean that
                        # this particular facette also matches the choosables assignment facettes:
                        # UserSession -> FacetteSelections  -> Facette !== Choosable -> FacetteAssignment -> Facettes

                        selection = user_selected_assignments[assignment.pk][0]
                        selection_weight_key = selection.weight
                        selection_weight_value = WEIGHT_MAP[selection_weight_key]

                        requires_negative_flag_update = (
                            selection.negative_handling_active
                            and assignment.assignment_type
                            == FacetteAssignment.AssignmentType.NEGATIVE
                        )
                        # See ADR-0035
                        if requires_negative_flag_update:
                            copied_assignment = deepcopy(assignment)
                            copied_assignment.assignment_type = (
                                FacetteAssignment.AssignmentType.BLOCKING
                            )
                            assignments_results[choosable.catalogue_id].append(
                                copied_assignment
                            )
                            negative_handling_active[choosable.catalogue_id].append(
                                copied_assignment.catalogue_id
                            )
                        else:
                            assignments_results[choosable.catalogue_id].append(
                                assignment
                            )

                        assignments_weight_map[assignment.catalogue_id] = (
                            selection_weight_value
                        )

        meta_values_loop = time()
        if has_meta_values:
            for choosable in choosables:
                # Step 2: Get Assignments from given Meta filters
                for meta_filter_widget in meta_filter_widgets:
                    meta_results, meta_negative_handling_active = (
                        meta_filter_widget.get_assignments_for_meta_values(
                            stored_meta_filter_values,
                            choosable,
                            session,
                        )
                    )
                    if meta_results is not None:
                        # make sure that these virtual assignments also feature weight and negative handling
                        weight = WEIGHT_MAP[meta_results.weight]
                        assignments_weight_map[meta_results.catalogue_id] = weight

                        if meta_negative_handling_active:
                            negative_handling_active[choosable.catalogue_id].append(
                                meta_results.catalogue_id
                            )

                        # The assignment is already maede blocking by get_assignments_for_meta_values earlier
                        # As that function has the MetaFilterValue present

                        assignments_results[choosable.catalogue_id].append(meta_results)

        scoring_loop = time()
        for choosable in choosables:
            # Step 3: Calculate final scores
            choosable_scores = FacetteAssignment.AssignmentType.get_score_map()
            if choosable.catalogue_id in assignments_results:
                assignments_this_choosable = assignments_results[choosable.catalogue_id]
                for assignment in assignments_this_choosable:
                    assignment_type = assignment.assignment_type
                    choosable_scores[assignment_type] += 1
                    choosable_scores["SCORE"] += (
                        choosable_scores[assignment_type] * SCORE_MAP[assignment_type]
                    )

            score_map[choosable.catalogue_id] = choosable_scores
            results.append(choosable)
            if len(assignments_results[choosable.catalogue_id]) > 0:
                choosable_count_with_at_least_one_assignment += 1
            if choosable_scores[FacetteAssignment.AssignmentType.POSITIVE] > 0:
                choosable_count_with_at_least_one_positive_assignment += 1

        serialize = time()
        # Fill up the serialization context
        serializer = RankedChoosableSerializer(results, many=True)
        serializer.context["session"] = session
        serializer.context["score_map"] = score_map
        serializer.context["assignments"] = assignments_results
        serializer.context["weight_map"] = assignments_weight_map
        serializer.context["negative_handling_active"] = negative_handling_active
        end = time()
        session.acknowledge(
            choosable_count_with_at_least_one_assignment,
            choosable_count_with_at_least_one_positive_assignment,
            selected_facettes.count(),
            prepare_duration=prepare - start,
            choosable_loop_duration=meta_values_loop - choosable_loop,
            meta_values_loop_duration=scoring_loop - meta_values_loop,
            scoring_loop_duration=serialize - scoring_loop,
            serialize_duration=end - serialize,
        )
        return serializer.data


class WidgetViewSet(ListModelMixin, GenericViewSet):
    queryset = Page.objects.all()

    @extend_schema(
        responses={
            status.HTTP_200_OK: OpenApiResponse(
                response=PolymorphicProxySerializer(
                    serializers=[
                        HTMLWidgetSerializer,
                        NavigationWidgetSerializer,
                        SessionVersionWidgetSerializer,
                        FacetteRadioSelectionWidgetSerializer,
                        FacetteSelectionWidgetSerializer,
                        ResultListWidgetSerializer,
                        ResultShareWidgetSerializer,
                        FeedbackWidgetSerializer,
                        MetaFilterWidgetSerializer,
                        OldVersionWidgetSerializer,
                        ResultListFilterConfigWidgetSerializer,
                    ],
                    component_name="MetaWidget",
                    resource_type_field_name="widget_type",
                    many=True,
                ),
                description="The list of widgets available to use",
            ),
        },
        parameters=[
            OpenApiParameter(
                "session_pk",
                OpenApiTypes.STR,
                OpenApiParameter.PATH,
                description="The session resultid",
                required=True,
            ),
            OpenApiParameter(
                "page_pk",
                OpenApiTypes.NUMBER,
                OpenApiParameter.PATH,
                description="The page id",
                required=True,
            ),
        ],
    )
    def list(self, request, *args, **kwargs):

        page_pk = kwargs.get("page_pk")
        cache_key = f"page-{page_pk}-widget"

        # If there is something in the cache, retrurn that
        cache_data = cache.get(cache_key)
        if cache_data:
            return Response(cache_data, headers={"cached": True})
        session: Session = Session.get(kwargs["session_pk"])
        obj: Page | None = None
        if page_pk:
            obj = Page.objects.filter(pk=page_pk).first()
        result = []

        if not obj:
            return Response(status=status.HTTP_400_BAD_REQUEST)

        # Check if the detail results _can_ be ignored
        ignore_cache = False
        widget: Widget
        for widget in obj.widget_list:
            if widget.ignore_cache():
                ignore_cache = True
                break

        widget: Widget
        for widget in obj.widget_list:
            type_str = f"{type(widget).__name__}Serializer"

            serializer_class = getattr(
                importlib.import_module("web.rest.widget"), type_str
            )
            # If no class was found -> Abort
            if serializer_class is None:
                return Response(status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            # Initialize the Serializer and carry out the serialization process
            results = serializer_class(widget)
            results.context["session"] = session
            result.append(results.data)

        # if there is no widget denying the cache, create one
        if not ignore_cache:
            cache.set(cache_key, result)

        return Response(result)
