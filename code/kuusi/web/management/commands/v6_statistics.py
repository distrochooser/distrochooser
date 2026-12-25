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

from django.core.management.base import BaseCommand, CommandParser
from web.models import (
    Session,
    TimeFrame,
    TimeFrameRow,
    Stats,
    Choosable,
    Click,
    SessionResult,
    MetaFilterValue,
)
from termcolor import colored
from tqdm import tqdm
from kuusi.settings import SESSION_NUMBER_OFFSET
from django.utils.timezone import now, datetime
from django.utils.dateparse import parse_datetime
from datetime import timedelta
from calendar import monthrange
from time import mktime
from django.db.models import Sum
from urllib.parse import urlparse
from tld import get_tld


class Command(BaseCommand):
    help = "Generate statistics"

    def add_arguments(self, parser: CommandParser):
        parser.add_argument("--start_date", type=str, nargs="?")
        parser.add_argument("--end_date", type=str, nargs="?")
        parser.add_argument("--year", type=int, nargs="?")
        parser.add_argument("--csv", action="store_true", default=False)
        parser.add_argument("--crawler_csv", action="store_true", default=False)
        parser.add_argument("--os_csv", action="store_true", default=False)

        # Backlinks options
        parser.add_argument("--backlinks_csv", action="store_true", default=False)
        parser.add_argument(
            "--unique_backlinks_csv", action="store_true", default=False
        )
        parser.add_argument("--base_url", type=str, nargs="?")

        parser.add_argument("--lang_csv", action="store_true", default=False)
        parser.add_argument("--browser_csv", action="store_true", default=False)

        parser.add_argument("--only_ack", action="store_true", default=False)
        parser.add_argument("--omit_threshold", action="store_true", default=False)

        # days only
        parser.add_argument("--days", action="store_true", default=False)
        parser.add_argument("--filter_referrer", type=str, nargs="?")
        parser.add_argument("--only_unique", action="store_true", default=False)

        parser.add_argument("--only_referrer", action="store_true", default=False)

    def generate_csv(self):
        frames = TimeFrame.objects.filter(
            time_frame_type=TimeFrame.TimeFrameType.MONTH
        ).order_by("date")
        content = "day;ack;non_ack;bot_ack;bot_non_ack;ack_stay_duration"
        for frame in frames:
            unix_time = int(mktime(frame.date.timetuple()))
            all_visitors = frame.all_visitors_raw
            non_ack = frame.hit_count
            ack = frame.result_count
            bot_non_ack = frame.all_crawlers_raw
            bot_ack = frame.crawler_with_result_raw
            ack_stay_duration = frame.raw_duration
            ack_referrer = frame.backlinks
            content += f"{unix_time};{ack};{non_ack};{bot_ack};{bot_non_ack};{ack_stay_duration}\n"

        print(content)

    def row_key_csv(
        self,
        row_type: TimeFrame.TimeFrameType,
        only_ack: bool = False,
        threshold: bool = True,
        base_url: str = "distrochooser.de",
    ) -> str:
        frames = TimeFrame.objects.filter(
            time_frame_type=TimeFrame.TimeFrameType.MONTH
        ).order_by("date")

        keys = {}

        ignore_keys = [
            "unknown",
            "127.0.0.1",
            "localhost",
        ]

        columns = []
        for frame in frames:
            month_str = frame.date.strftime("%b %y")
            rows = (
                TimeFrameRow.objects.filter(time_frame=frame)
                .filter(row_type=row_type)
                .order_by("-row_value_no_ack")
                .order_by("-row_value_with_ack")
            )

            month_results = {}
            for row in rows:
                key = row.row_key
                ignore_it = False
                for ignored_key in ignore_keys:
                    if (
                        key.lower() == ignored_key.lower()
                        or ignored_key.lower() in key.lower()
                    ):
                        ignore_it = True
                        break
                if not ignore_it:
                    if (
                        key != "Other"
                        and row_type == TimeFrameRow.TimeFrameRowType.REFERRER
                    ):

                        if "android-app://" in key:
                            key = "Android apps"
                        elif base_url in key:
                            key = "Self refer"
                        else:
                            if not key.startswith("http"):
                                key = f"http://{key}"
                            try:
                                parts = get_tld(key, as_object=True)
                                key = f"{parts.domain}.{parts.tld}"
                            except:
                                ignore_it = True
                        if not key:
                            key = "Other"
                    if not ignore_it:
                        row_key_sum = (
                            row.row_value_no_ack + row.row_value_with_ack
                            if not only_ack
                            else row.row_value_with_ack
                        )
                        if key in month_results:
                            month_results[key] += row_key_sum
                        else:
                            month_results[key] = row_key_sum
            keys[month_str] = month_results

        # get rid of small ones
        return self._get_content(keys, threshold)

    def _get_content(self, haystack: dict, threshold: bool) -> str:

        others = []

        top = {}

        all_sum = 0

        for month_str, month_results in haystack.items():
            for key, count in month_results.items():
                all_sum += count

        for month_str, month_results in haystack.items():
            for key, count in month_results.items():
                percentage = count / all_sum
                top[key] = percentage
        top = {k: v for k, v in sorted(top.items(), key=lambda item: -item[1])}
        ignore_list = []
        for key, value in top.items():
            if threshold and value < 0.00005:
                ignore_list.append(key)
        other_count = {}
        columns = []

        for month_str, month_results in haystack.items():
            key: str
            for key, value in month_results.items():
                if key not in ignore_list:
                    if key not in columns:
                        columns.append(key)
                else:
                    if month_str not in other_count:
                        other_count[month_str] = 0
                    other_count[month_str] += value
        columns.append("Other")
        content = "month;" + ";".join(columns) + "\n"

        for month, key_stats in haystack.items():
            key_stats["Other"] = other_count[month] if month in other_count else 0
            row = [month]
            for column in columns:
                appened = False
                for crawler, count in key_stats.items():
                    if column == crawler:
                        row.append(str(count))
                        appened = True
                        break
                if not appened:
                    row.append("0")
            content += ";".join(row) + "\n"
        return content

    def generate_crawler_csv(self, threshold):
        print(
            self.row_key_csv(
                TimeFrameRow.TimeFrameRowType.CRAWLER, False, not threshold
            )
        )

    def generate_os_csv(self, only_ack: bool):
        print(self.row_key_csv(TimeFrameRow.TimeFrameRowType.OS, only_ack))

    def generate_backlinks_csv(self, only_ack: bool, threshold: bool, base_url: str):
        print(
            self.row_key_csv(
                TimeFrameRow.TimeFrameRowType.REFERRER,
                only_ack,
                not threshold,
                base_url,
            )
        )

    def generate_browser_csv(self, only_ack: bool):
        print(self.row_key_csv(TimeFrameRow.TimeFrameRowType.BROWSER, only_ack))

    def generate_lang_csv(self, only_ack: bool):
        print(self.row_key_csv(TimeFrameRow.TimeFrameRowType.LANGUAGE, only_ack, False))

    def generate_unique_backlinks_csv(self, only_ack: bool):
        frames = TimeFrame.objects.all().order_by("date")
        content = "month;unique_backlinks\n"
        for frame in frames:
            month_str = frame.date.strftime("%b %y")
            content += f"{month_str};{frame.unique_backlinks}\n"

        print(content)

    def generate_days(
        self,
        only_ack: bool,  # only acknowledged
        only_referrer: bool,  # only session with a result
        base_url: string,  # count <base_url> as self referrer
        filter_referrer: str | None,  # filter only by this referrer
        only_unique: bool,  # only add unique values
    ):
        sessions = Session.objects.all().order_by("started")
        packages = {}
        for session in tqdm(sessions):
            ack_requirement = only_ack and session.is_ack or not only_ack
            referrer_requirement = (
                not only_referrer
                or only_referrer
                and session.referrer
                and base_url not in session.referrer
            )
            filter_referrer_requirement = (
                not filter_referrer
                or session.referrer
                and filter_referrer in session.referrer
            )
            only_unique_requirement = (
                not only_unique
                or session.referrer
                and session.referrer not in packages[year][month][day]
            )

            year = session.started.year
            month = session.started.month
            day = session.started.day

            if year not in packages:
                packages[year] = {}
                for i in range(1, 13):
                    packages[year][i] = {}

            if day not in packages[year][month]:
                packages[year][month][day] = []

            if (
                ack_requirement
                and referrer_requirement
                and filter_referrer_requirement
                and only_unique_requirement
            ):
                packages[year][month][day].append(session.referrer)

        content = ""
        for year, months in packages.items():
            for month, days in months.items():
                content += f"{year};"
                for day in days:
                    content += f"{len(days[day])};"
                content += "\n"
        print(content)

    def update_public_stats(self):
        tests = SESSION_NUMBER_OFFSET + Session.objects.filter(is_ack=True).count()
        clicks = SESSION_NUMBER_OFFSET + Session.objects.all().count()
        Stats.objects.all().delete()
        Stats(tests=tests, clicks=clicks).save()

    def handle(self, *args, **options):
        if options["csv"]:
            self.generate_csv()
            return
        if options["crawler_csv"]:
            self.generate_crawler_csv(options["omit_threshold"])
            return
        if options["days"]:
            self.generate_days(
                options["only_ack"],
                options["only_referrer"],
                options["base_url"],
                options["filter_referrer"],
                options["only_unique"],
            )
            return

        if options["os_csv"]:
            self.generate_os_csv(options["only_ack"])
            return
        if options["lang_csv"]:
            self.generate_lang_csv(options["only_ack"])
            return
        if options["backlinks_csv"]:
            self.generate_backlinks_csv(
                options["only_ack"], options["omit_threshold"], options["base_url"]
            )
            return
        if options["unique_backlinks_csv"]:
            self.generate_unique_backlinks_csv(options["only_ack"])
            return
        if options["browser_csv"]:
            self.generate_browser_csv(options["only_ack"])
            return

        print(f"Setting public stats...")

        year = options["year"]
        timeframe_type = TimeFrame.TimeFrameType.MONTH
        end_date = None
        start_date = None
        start_option = options["start_date"]

        if not start_option:
            self.update_public_stats()
        else:
            print(f"{colored('Omitting', 'magenta')} updating puiblic statistics.")
        if year:
            start_date = parse_datetime(f"{year}-01-01 00:00:00").astimezone()
            end_date = parse_datetime(f"{year}-12-31 23:59:59").astimezone()
        else:
            now_date = now()

            end_date = (
                now_date.replace(
                    day=monthrange(now_date.year, now_date.month)[1],
                    hour=23,
                    minute=59,
                    second=59,
                )
                if not options["end_date"]
                else parse_datetime(options["end_date"])
            ).astimezone()
            if start_option:
                start_date = parse_datetime(start_option).astimezone()
                timeframe_type = TimeFrame.TimeFrameType.INTERVAL
            else:
                start_date = end_date.replace(
                    day=1, hour=0, minute=0, second=0, microsecond=0
                )

        print(
            f"Timespan is {colored(start_date, 'magenta')} to {colored(end_date, 'red')}"
        )
        sessions = Session.objects.filter(
            started__gte=start_date, started__lte=end_date
        ).order_by("started")
        print(f"Found {colored(sessions.count(), "magenta")} session")

        timeframe_groups = {}

        for session in tqdm(sessions):
            month_str = session.started.strftime("%Y-%m")
            if month_str not in timeframe_groups:
                timeframe_groups[month_str] = []

            timeframe_groups[month_str].append(session)

        print(
            f"Found {colored(timeframe_groups.keys().__len__(), "magenta")} groups for time frame type {colored(timeframe_type, 'yellow')}"
        )

        key_str: str
        sessions: list[Session]
        for key_str, sessions in timeframe_groups.items():
            relative_start_str = f"{key_str}-01"
            relative_start = parse_datetime(relative_start_str).astimezone()

            end_day = monthrange(relative_start.year, relative_start.month)[1]
            relative_end_str = f"{key_str}-{end_day}"
            relative_end = parse_datetime(relative_end_str).astimezone()

            start_to_use = relative_start if relative_start > start_date else start_date
            end_to_use = relative_end if relative_end < end_date else end_date

            print(
                f"Package timespan is {colored(start_to_use, 'magenta')} to {colored(end_to_use, 'red')}"
            )

            # Make sure the TimeFrames are always up to date
            TimeFrame.objects.filter(
                date=start_to_use,
                end_date=end_to_use,
                time_frame_type=timeframe_type,
            ).delete()

            frame = TimeFrame(
                time_frame_type=timeframe_type,
                end_date=end_to_use,
                date=start_to_use,
                year=start_date.year,
                created=now(),
            )
            frame.save()

            frame = TimeFrame.objects.get(
                time_frame_type=timeframe_type,
                date=start_to_use,
                end_date=end_to_use,
            )

            ## Generic informations

            all_count = len(sessions)
            all_with_ack_count = len(list(filter(lambda s: s.is_ack, sessions)))

            # For container visiblity
            # do not include imported sessions
            # as the v5 version did not feature container visibility checks.
            container_visible_with_ack = len(
                list(
                    filter(
                        lambda s: s.is_ack
                        and s.is_container_visible
                        and not s.imported_from_session,
                        sessions,
                    )
                )
            )
            container_visible_no_ack = len(
                list(
                    filter(
                        lambda s: not s.is_ack
                        and s.is_container_visible
                        and not s.imported_from_session,
                        sessions,
                    )
                )
            )

            imported_sessions_count_with_ack = len(
                list(filter(lambda s: s.imported_from_session and s.is_ack, sessions))
            )
            imported_sessions_count_no_ack = len(
                list(
                    filter(lambda s: s.imported_from_session and not s.is_ack, sessions)
                )
            )

            language_codes = {}
            entry_points = {}

            prop_map = {}
            properties = ["language_code", "entry_point", "user_agent", "referrer"]
            row_types = {
                "language_code": TimeFrameRow.TimeFrameRowType.LANGUAGE,
                "entry_point": TimeFrameRow.TimeFrameRowType.ENTRY_POINT,
                "user_agent": TimeFrameRow.TimeFrameRowType.USER_AGENT,
                "referrer": TimeFrameRow.TimeFrameRowType.REFERRER,
            }

            day_results = {}
            duration_sum = 0
            facettes_count_sum = 0
            meta_filter_values_count_sum = 0
            list_length_sum = 0
            list_length_positive_sum = 0
            results_per_session_sum = 0
            session_versions = {}
            for s in tqdm(sessions):
                day = s.started.strftime("%d")
                if day not in day_results:
                    day_results[day] = 0
                day_results[day] += 1

                version_key = "none"
                if s.version:
                    version_key = s.version.catalogue_id

                if version_key not in session_versions:
                    session_versions[version_key] = {
                        "ack": 0,
                        "no_ack": 0,
                    }
                session_versions[version_key] = {
                    "ack": (
                        session_versions[version_key]["ack"] + 1
                        if s.is_ack
                        else session_versions[version_key]["ack"]
                    ),
                    "no_ack": (
                        session_versions[version_key]["no_ack"] + 1
                        if not s.is_ack
                        else session_versions[version_key]["no_ack"]
                    ),
                }

                if s.is_ack and s.ack_date_time:
                    duration_sum += (s.ack_date_time - s.started).seconds
                    # ADR-0043: Result statistics
                    session_results = SessionResult.objects.filter(session=s)
                    results_per_session_sum += session_results.count()
                    facettes_count_sum += session_results.aggregate(
                        facettes_count=Sum("facettes_count", default=0)
                    )["facettes_count"]
                    meta_filter_values_count_sum += MetaFilterValue.objects.filter(
                        session=s
                    ).count()
                    list_length_sum += session_results.aggregate(
                        list_length=Sum("list_length", default=0)
                    )["list_length"]
                    list_length_positive_sum += session_results.aggregate(
                        list_length_positive=Sum("list_length_positive", default=0)
                    )["list_length_positive"]

                for prop in properties:
                    row_type = row_types[prop]

                    attribute_value = s.__getattribute__(prop)
                    transformed_value = TimeFrameRow.TimeFrameRowType.transform(
                        row_type, attribute_value
                    )
                    for item_type, prop_value in transformed_value.items():
                        if item_type not in prop_map:
                            prop_map[item_type] = {}
                        if prop_value not in prop_map[item_type]:
                            prop_map[item_type][prop_value] = [0, 0]

                        with_ack_count = prop_map[item_type][prop_value][0] + (
                            1 if s.is_ack else 0
                        )
                        no_ack_count = prop_map[item_type][prop_value][1] + (
                            1 if not s.is_ack else 0
                        )
                        prop_map[item_type][prop_value] = [
                            with_ack_count,
                            no_ack_count,
                        ]
            TimeFrameRow.objects.filter(time_frame=frame).delete()
            for prop_type, stats in prop_map.items():
                for key, value in stats.items():
                    row_value_with_ack = value[0]
                    row_value_no_ack = value[1]

                    TimeFrameRow(
                        time_frame=frame,
                        row_type=prop_type,
                        row_key=key,
                        row_value_with_ack=row_value_with_ack,
                        row_value_no_ack=row_value_no_ack,
                    ).save()

            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.ALL_COUNT,
                row_value_with_ack=all_with_ack_count,
                row_value_no_ack=all_count - all_with_ack_count,
            ).save()
            top_day_key = None
            top_day_sessions = 0
            worst_day_key = None
            worst_day_sessions = 9999999999999999999999
            for day, session_count in day_results.items():
                if session_count > top_day_sessions:
                    top_day_key = day
                    top_day_sessions = session_count
                if session_count < worst_day_sessions:
                    worst_day_sessions = session_count
                    worst_day_key = day

            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.TOP_DAY,
                row_key=top_day_key,
                row_value_with_ack=top_day_sessions,
                row_value_no_ack=0,
            ).save()

            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.WORST_DAY,
                row_key=worst_day_key,
                row_value_with_ack=worst_day_sessions,
                row_value_no_ack=0,
            ).save()

            clicks = Click.objects.filter(session__pk__in=[a.pk for a in sessions])
            for choosable in Choosable.objects.all():
                TimeFrameRow(
                    time_frame=frame,
                    row_type=TimeFrameRow.TimeFrameRowType.CLICKS,
                    row_key=choosable.catalogue_id,
                    row_value_with_ack=0,
                    row_value_no_ack=clicks.filter(choosable=choosable).count(),
                ).save()

            for version, count in session_versions.items():
                TimeFrameRow(
                    time_frame=frame,
                    row_type=TimeFrameRow.TimeFrameRowType.VERSION,
                    row_key=version,
                    row_value_with_ack=session_versions[version]["ack"],
                    row_value_no_ack=session_versions[version]["no_ack"],
                ).save()

            average_duration = 0
            if all_with_ack_count > 0:
                average_duration = duration_sum / all_with_ack_count
            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.DURATION,
                row_key=None,
                row_value_with_ack=average_duration,
                row_value_no_ack=0,
            ).save()

            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.CTR_TEST,
                row_key=None,
                row_value_with_ack=container_visible_with_ack,
                row_value_no_ack=container_visible_no_ack,
            ).save()

            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.IMPORTED,
                row_key=None,
                row_value_with_ack=imported_sessions_count_with_ack,
                row_value_no_ack=imported_sessions_count_no_ack,
            ).save()

            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.LIST_LENGTH,
                row_key=None,
                row_value_with_ack=(
                    list_length_sum / results_per_session_sum
                    if results_per_session_sum > 0
                    else 0
                ),
                row_value_no_ack=0,
            ).save()
            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.LIST_LENGTH_POS,
                row_key=None,
                row_value_with_ack=(
                    list_length_positive_sum / results_per_session_sum
                    if results_per_session_sum > 0
                    else 0
                ),
                row_value_no_ack=0,
            ).save()
            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.FACETTE_COUNT,
                row_key=None,
                row_value_with_ack=(
                    facettes_count_sum / results_per_session_sum
                    if results_per_session_sum > 0
                    else 0
                ),
                row_value_no_ack=0,
            ).save()
            TimeFrameRow(
                time_frame=frame,
                row_type=TimeFrameRow.TimeFrameRowType.META_FILTER_VALUES,
                row_key=None,
                row_value_with_ack=(
                    meta_filter_values_count_sum / results_per_session_sum
                    if results_per_session_sum > 0
                    else 0
                ),
                row_value_no_ack=0,
            ).save()
