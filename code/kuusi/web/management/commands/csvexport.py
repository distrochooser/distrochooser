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
from user_agents import parse


class Command(BaseCommand):
    help = "Generate CSV data"

    def add_arguments(self, parser: CommandParser):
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
                    elif (
                        key != "Other"
                        and row_type == TimeFrameRow.TimeFrameRowType.USER_AGENT
                    ):
                        try:
                            ua = parse(key)
                            key = ua.browser.family
                            # Ignore any "bot" user agent and merge Mobile and desktop together
                            if ua.is_bot or "bot" in key:
                                ignore_it = True
                            else:
                                if ua.is_mobile:
                                    key = key.replace("Mobile", "").strip()
                                for needle in ["iOS", "Android"]:
                                    if needle in key:
                                        key = key.replace(needle, "").strip()

                        except:
                            ignore_it = True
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
        print(self.row_key_csv(TimeFrameRow.TimeFrameRowType.USER_AGENT, only_ack))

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
