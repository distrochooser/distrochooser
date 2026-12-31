"""
distrochooser
Copyright (C) 2014-2027 Christoph Müller <distrochooser@chmr.eu>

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

from django.contrib import admin
from django.contrib.admin import SimpleListFilter
from kuusi.settings import DEBUG

from web.models import (
    OldVersionWidget,
    GivenFeedback,
    MetaFilterValue,
    Choosable,
    Feedback,
    AssignmentFeedback,
    MetaFilterWidget,
    LanguageFeedback,
    Page,
    FacetteRadioSelectionWidget,
    HTMLWidget,
    NavigationWidget,
    FacetteSelectionWidget,
    Facette,
    FacetteBehaviour,
    SessionVersionWidget,
    Session,
    SessionMeta,
    SessionVersion,
    FacetteSelection,
    ResultShareWidget,
    ResultListWidget,
    FacetteAssignment,
    PageMarking,
    ChoosableMeta,
    TimeFrame,
    TimeFrameCell,
    TimeFrameRow,
    Violation,
    Stats,
    Click,
    ResultListFilterConfigWidget,
    Glossary,
    SessionResult,
)

from django.utils.timezone import now
from calendar import monthrange


class SessionAdmin(admin.ModelAdmin):
    list_display = (
        "started",
        "duration_str",
        "entry_point",
        "referrer",
        "language_code",
        "result_id",
        "user_agent",
        "is_bot",
        "is_container_visible",
        "is_ack",
        "import_date_time",
        "imported_from_session",
    )

    def has_change_permission(self, request, obj=None):
        return True

    list_filter = [
        "is_container_visible",
        "is_ack",
        "is_bot",
        "language_code",
        "entry_point",
        "import_date_time",
    ]


class SessionResultAdmin(admin.ModelAdmin):
    list_display = (
        "session",
        "created",
        "facettes_count",
        "list_length_positive",
        "list_length",
        "prepare_duration",
        "choosable_loop_duration",
        "meta_values_loop_duration",
        "scoring_loop_duration",
        "serialize_duration",
        "duration",
    )


class FacetteSelectionAdmin(admin.ModelAdmin):
    list_display = (
        "facette",
        "weight",
        "session",
        "import_date_time",
        "imported_from_answer",
    )

    def has_change_permission(self, request, obj=None):
        return False

    list_filter = ["imported_from_answer"]


class FacetteAdmin(admin.ModelAdmin):
    list_display = ("catalogue_id", "description", "topic", "order", "image_path")


def create_violation(user_agent: str, end_date):
    if (
        Violation.objects.filter(
            user_agent=user_agent,
            valid_until=end_date,
        ).count()
        == 0
    ):
        Violation(
            user_agent=user_agent,
            reason=(
                f"You have been blocked"
                if not end_date
                else f"You have been timed out until {end_date}"
            ),
            valid_until=end_date,
        ).save()


def block(frame: TimeFrame, this_month: bool = True):
    end_date = None
    if this_month:
        end_date = now()
        end_date = end_date.replace(day=monthrange(end_date.year, end_date.month)[1])

    for key, value in frame.crawler_over_average_raw.items():
        create_violation(key, end_date)


@admin.action(description="Block crawlers over average this month")
def block_this_month(modeladmin, request, queryset):
    frame: TimeFrameRow
    for frame in queryset:
        block(frame, True)


@admin.action(description="Block crawlers over average permanent")
def block_permanent(modeladmin, request, queryset):
    frame: TimeFrameRow
    for frame in queryset:
        block(frame, False)


class TimeFrameAdmin(admin.ModelAdmin):
    list_per_page = 12
    list_display = (
        "time_frame_type",
        "created",
        "date",
        "end_date",
        "rank",
        "all_visitors",
        "visitor_estimate",
        "all_crawlers",
        "backlinks",
        "container_visiblility",
        "results",
        "daily",
        "duration",
        "list_length",
        "list_length_positive",
        "versions",
        "entry_points",
        "top_language_results",
        "top_hit_domain",
        "top_result_domain",
        "top_result_os",
        "clicks",
    )
    ordering = ("-time_frame_type", "date")
    list_filter = ["time_frame_type", "date", "year"]
    actions = [block_this_month, block_permanent]
    readonly_fields = (
        "time_frame_type",
        "created",
        "date",
        "end_date",
        "rank",
        "all_visitors",
        "all_visitors_of_year",
        "visitor_estimate",
        "percentage_of_year",
        "backlinks",
        "container_visiblility",
        "results",
        "daily",
        "duration",
        "facette_count",
        "meta_filter_value_count",
        "list_length",
        "list_length_positive",
        "top_language_results",
        "top_hit_domain",
        "top_result_domain",
        "top_result_os",
        "top_result_day",
        "all_crawlers",
        "clicks",
        "versions",
        "entry_points",
        "top_hit_crawlers",
        "crawler_with_result",
        "crawler_over_average",
    )


class ZeroAckFilter(SimpleListFilter):

    title = "No ACK"
    parameter_name = "no_ack"

    def lookups(self, request, model_admin):
        return [("True", "True")]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(ack_percentage__gt=0)


@admin.action(description="Block user agent permanent")
def block_permanent(modeladmin, request, queryset):
    frame: TimeFrameRow
    for frame in queryset:
        create_violation(frame.row_key, None)


@admin.action(description="Timeout user agent this month")
def block_this_month(modeladmin, request, queryset):
    end_date = now()
    end_date = end_date.replace(day=monthrange(end_date.year, end_date.month)[1])
    frame: TimeFrameRow
    for frame in queryset:
        create_violation(frame.row_key, end_date)


class TimeFrameRowAdmin(admin.ModelAdmin):
    list_display = (
        "time_frame",
        "row_type",
        "row_key",
        "ack_percentage",
        "row_value_with_ack",
        "row_value_no_ack",
    )
    list_filter = ["time_frame", "row_type", ZeroAckFilter]
    actions = [block_permanent, block_this_month]


class TimeFrameCellAdmin(admin.ModelAdmin):
    list_display = (
        "pk",
        "time_frame",
        "key",
        "content",
    )


class PageAdmin(admin.ModelAdmin):
    list_display = ("catalogue_id", "index")


class ChoosableAdmin(admin.ModelAdmin):
    list_display = ("catalogue_id", "name")


class ViolationAdmin(admin.ModelAdmin):
    list_display = (
        "user_agent",
        "created",
        "action",
        "valid_until",
        "reason",
        "more_context",
        "last_hit",
        "hits",
        "invalidated",
    )


class StatsAdmin(admin.ModelAdmin):
    list_display = (
        "pk",
        "clicks",
        "tests",
    )


class ClickAdmin(admin.ModelAdmin):
    list_display = (
        "clicked",
        "session",
        "choosable",
    )


class ChoosableMetaAdmin(admin.ModelAdmin):
    list_display = ("meta_choosable", "variants", "meta_name", "meta_value")
    list_filter = ["meta_choosable", "meta_name"]


class MetaFilterValueAdmin(admin.ModelAdmin):
    list_display = ("session", "key", "value", "weight", "negative_handling_active")


class GivenFeedbackAdmin(admin.ModelAdmin):
    list_display = (
        "session",
        "is_bug",
        "is_public",
        "can_be_shared",
        "is_imported",
        "text",
        "feedback",
    )
    list_filter = ["is_bug", "is_imported", "can_be_shared", "is_public"]
    readonly_fields = ("session", "is_imported", "can_be_shared")


class FacetteAssignmentAdmin(admin.ModelAdmin):
    list_display = ("catalogue_id", "assignment_type", "facettes_str", "choosables_str")

    list_filter = ["assignment_type"]


class GlossaryAdmin(admin.ModelAdmin):
    list_display = ("key", "definition", "links")


[
    admin.site.register(*models)
    for models in [
        (Glossary, GlossaryAdmin),
        (Stats, StatsAdmin),
        (Click, ClickAdmin),
        (OldVersionWidget,),
        (Violation, ViolationAdmin),
        (TimeFrameCell, TimeFrameCellAdmin),
        (TimeFrame, TimeFrameAdmin),
        (TimeFrameRow, TimeFrameRowAdmin),
        (Choosable, ChoosableAdmin),
        (GivenFeedback, GivenFeedbackAdmin),
        (ChoosableMeta, ChoosableMetaAdmin),
        (Page, PageAdmin),
        (SessionResult, SessionResultAdmin),
        (HTMLWidget,),
        (NavigationWidget,),
        (FacetteSelectionWidget,),
        (FacetteRadioSelectionWidget,),
        (MetaFilterWidget,),
        (MetaFilterValue, MetaFilterValueAdmin),
        (Facette, FacetteAdmin),
        (FacetteBehaviour,),
        (Session, SessionAdmin),
        (SessionMeta,),
        (SessionVersion,),
        (FacetteSelection, FacetteSelectionAdmin),
        (ResultShareWidget,),
        (ResultListWidget,),
        (SessionVersionWidget,),
        (ResultListFilterConfigWidget,),
        (FacetteAssignment, FacetteAssignmentAdmin),
        (PageMarking,),
        (Feedback,),
        (AssignmentFeedback,),
        (LanguageFeedback,),
    ]
]
