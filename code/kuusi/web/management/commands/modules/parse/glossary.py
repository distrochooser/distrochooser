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

from typing import Dict, List, Callable, Any
from web.models import Glossary
from logging import getLogger

logger = getLogger("command")


def create_glossary(_: Callable, haystack: Dict) -> List[Glossary]:
    """
    Create glossary entries from the haystack
    """
    Glossary.objects.all().delete()
    results = []
    for key, properties in haystack.items():
        logger.info(f"New glossary entry: {key}")

        links_str = ",".join(properties["links"]) if "links" in properties else ""
        links_str = links_str.strip(",")
        entry = Glossary(key=key, definition=properties["definition"], links=links_str)
        entry.save()

        results.append(entry)

    return results
