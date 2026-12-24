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

from requests import post
from kuusi.settings import DISCORD_HOOK, KUUSI_URL, KUUSI_ICON
from web.models import Session
from langcodes import standardize_tag
from unicodedata import lookup
from urllib3.util import parse_url
from threading import Thread


def get_flag_str(lang_code: str) -> str:
    flag_str = ""
    for char in lang_code:
        try:
            flag_str += lookup(f"REGIONAL INDICATOR SYMBOL LETTER {char}")
        except:
            flag_str += "❓"
    return flag_str


def do_hook_request(payload: dict):
    if not DISCORD_HOOK:
        return

    headers = {"content-type": "application/json"}
    # run into separate thread
    try:
        t = Thread(
            target=post,
            kwargs={
                "url": DISCORD_HOOK,
                "headers": headers,
                "json": payload,
            },
        )
        t.start()
    except:
        pass


def fire_hook(
    content,
    session: Session | None,
    title: str,
    color: int,
    link: str,
    additionalEmbeds: list = [],
):
    if not DISCORD_HOOK:
        return
    if not content or len(content) == 0:
        return

    instance_url = parse_url(KUUSI_URL)
    ref = None
    session_link = None
    lang_code = None
    if session:
        ref = "" if not session.referrer else f" from: {session.referrer}"
        lang_code = session.language_code
    data = {
        "username": f"{instance_url.host}",
        "avatar_url": KUUSI_ICON,
    }

    # leave this out if you dont want an embed

    # for all params, see https://discordapp.com/developers/docs/resources/channel#embed-object
    data["embeds"] = [
        {
            "color": color,
            "fields": [
                {
                    "name": "Language",
                    "value": lang_code,
                },
                {
                    "name": "Session",
                    "value": (
                        f"{session}@{instance_url.host} ({ref})" if session else None
                    ),
                },
                {
                    "name": "Browser",
                    "value": session.user_agent if session else None,
                },
                {"name": title, "value": content},
                {"name": "Link", "value": link},
            ],
        }
    ]
    if len(additionalEmbeds) > 0:
        for embed in additionalEmbeds:
            data["embeds"].append(embed)
    data["embeds"][0]["fields"] = list(
        filter(lambda f: f["value"] is not None, data["embeds"][0]["fields"])
    )
    do_hook_request(data)
