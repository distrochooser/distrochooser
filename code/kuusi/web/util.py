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

from __future__ import annotations

from typing import Any, Dict, List
from django.apps import apps
from django.core.cache import cache
from os.path import join, exists
from collections import OrderedDict
from kuusi.settings import LONG_CACHE_TIMEOUT
from json import loads, dumps


from kuusi.settings import (
    LOCALE_PATHS,
    ENABLE_TRANSLATION_MODE,
    DEFAULT_LANGUAGE_CODE,
    KUUSI_ICON,
    KUUSI_LOGO,
    KUUSI_NAME,
    FRONTEND_URL,
    ADDITIONAL_TAGS,
)
from os import listdir
from datetime import timedelta
from re import match


def get_translation_haystack(
    translations: Dict[str, Dict[str, str]], language_code: str
) -> Dict[str, str]:
    """
    As the user can provide translations -> use them
    """
    raw = translations[language_code]
    if not ENABLE_TRANSLATION_MODE:
        return raw
    cache_key = f"translation-{language_code}-feedback"
    cached = cache.get(cache_key)
    approved_provided_feedback = None
    if cached:
        approved_provided_feedback = cached
    else:
        approved_provided_feedback = (
            apps.get_model("web", "LanguageFeedback")
            .objects.filter(is_approved=True)
            .filter(session__language_code=language_code)
        )
        cache.set(cache_key, approved_provided_feedback, LONG_CACHE_TIMEOUT)

    for element in approved_provided_feedback:
        # As the model LanguageFeedback is not imported, we receive
        # typing errors otherwise.
        # To prevent these, we use # type: ignore here, even as ugly
        key = str(element.language_key)  # type: ignore
        value = str(element.value)  # type: ignore
        raw[key] = value

    return raw


TRANSLATIONS = {}
AVAILABLE_LANGUAGES = {}


def hot_load_translations(**kwargs):
    path = join(LOCALE_PATHS[0])
    files = listdir(path)
    files.sort()
    for file in files:
        language_file_match = match("lang-(?P<lang_code>[a-z\-]+).json", file)
        if language_file_match:
            # The full code between the "lang-" prefix and the ".json" suffix is
            # kept, so codes with a subtag (zh-hans, zh-hant) stay distinct
            # instead of collapsing onto the primary subtag.
            language_code = language_file_match.group("lang_code")
            if language_code not in TRANSLATIONS:
                TRANSLATIONS[language_code] = {}
            full_path = join(path, file)
            content = loads(open(full_path, "r").read())
            endonym = None
            for key, value in content.items():
                TRANSLATIONS[language_code][key] = value
                if key == "endonym":
                    endonym = value
            if not endonym:
                raise Exception("Translation has no endonym")

            AVAILABLE_LANGUAGES[language_code] = endonym


def is_language_present(lang):
    return lang in TRANSLATIONS


def get_valid_language_code(language_code: str) -> str:
    lang = language_code
    if not language_code:
        lang = DEFAULT_LANGUAGE_CODE
    if not is_language_present(language_code):
        lang = DEFAULT_LANGUAGE_CODE
    return lang


def get_language_codes() -> List[str]:
    got = list(TRANSLATIONS.keys())
    got.sort()
    return got


def get_meta_tags(language_code: str) -> Dict[str, any]:
    cache_key = f"meta-tags-{language_code}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    tags = {}
    lang = get_valid_language_code(language_code)
    description_text = get_translation("description_text", lang)

    tags["title"] = KUUSI_NAME
    tags["twitter:title"] = KUUSI_NAME
    tags["og:site_name"] = KUUSI_NAME
    tags["icon"] = KUUSI_ICON  # To pass it into link rel
    tags["logo"] = KUUSI_LOGO
    # Set all descriptive tags
    if description_text != "description_text":
        tags["og:description"] = description_text
        tags["twitter:description"] = description_text
        tags["description"] = description_text

    # Set generic (OGP) Tags
    tags["og:type"] = "website"
    tags["og:locale"] = lang
    tags["og:locale:alternate"] = get_language_codes()
    tags["og:title"] = KUUSI_NAME
    tags["og:url"] = FRONTEND_URL
    tags["theme-color"] = "#158cba"

    # Set Twitter tags
    tags["twitter:card"] = ("summary",)
    tags["twitter:image"] = KUUSI_LOGO

    # Build images -> use Nuxt keys here to allow multiple images
    image_map = {KUUSI_ICON: [200, 200], KUUSI_LOGO: [1200, 600]}
    tags["ogImage"] = []
    for url, dimensions in image_map.items():
        tags["ogImage"].append(
            {
                "alt": f"Logo: {KUUSI_NAME} {dimensions[0]}x{dimensions[1]}",
                "url": url,
                "width": dimensions[0],
                "height": dimensions[1],
                "type": "image/svg+xml",
            }
        )
    for key, value in ADDITIONAL_TAGS.items():
        tags[key] = value
    # add additional tags

    cache.set(cache_key, tags)
    return tags


def get_translation(key: str | None, language_code: str) -> str:
    if language_code is None:
        return key
    if not key:
        return "no-translation"
    if language_code not in TRANSLATIONS:
        return key

    if key not in TRANSLATIONS[language_code]:
        return key

    return TRANSLATIONS[language_code][key]


def get_interval_string(
    raw_value: float, language_code: str, suffix: bool = True
) -> str:
    """
    Get a string <value> <unit> from the given raw_value

    @param float raw_value: The year value
    """
    test = timedelta(weeks=raw_value * 52)
    value = raw_value
    suffix = get_translation("update-interval-suffix", language_code) if suffix else ""
    unit = get_translation(
        ("update_interval_year" if raw_value == 1 else "update_interval_years"),
        language_code,
    )
    if test.days < 31:
        value = raw_value * 52
        unit = get_translation(
            "update_interval_week" if value == 1 else "update_interval_weeks",
            language_code,
        )
    elif test.days < 365:
        value = 12 * raw_value
        unit = get_translation(
            "update_interval_month" if value == 1 else "update_interval_months",
            language_code,
        )
    return f"{value:.2f} {unit} {suffix}"
