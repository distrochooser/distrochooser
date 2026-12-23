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

from typing import Dict, List, Callable, Type, Any
from web.models import (
    FeedbackWidget,
    MetaFilterWidget,
    MetaFilterWidgetStructure,
    Page,
    Widget,
    HTMLWidget,
    SessionVersionWidget,
    FacetteSelectionWidget,
    NavigationWidget,
    ResultShareWidget,
    ResultListWidget,
    FacetteRadioSelectionWidget,
    OldVersionWidget,
    ResultListFilterConfigWidget,
    SessionVersion,
)
from logging import getLogger

logger = getLogger("command")


def create_widgets(
    get_or_default: Callable[[str, Dict], Any], haystack: Dict
) -> List[Widget]:
    got = []

    key_map = {
        "html": HTMLWidget,
        "version": SessionVersionWidget,
        "selection": FacetteSelectionWidget,
        "radio": FacetteRadioSelectionWidget,
        "share": ResultShareWidget,
        "result": ResultListWidget,
        "navigation": NavigationWidget,
        "metafilter": MetaFilterWidget,
        "feedback": FeedbackWidget,
        "oldversion": OldVersionWidget,
        "resultlistfilterconfig": ResultListFilterConfigWidget,
    }
    prop_map: Dict[str, Dict[str, Type]] = {
        "html": {"template": str},
        "selection": {"topic": str},
        "radio": {"topic": str},
        "metafilter": {"structure": MetaFilterWidgetStructure},
    }
    # check validity in terms of type definitions:
    for key in haystack.keys():
        if key not in key_map:
            raise Exception(f"Key of widget type not found: {key}")

    for key, widget_class in key_map.items():
        if key in haystack:
            elements = haystack[key]
            for catalogue_id, properties in elements.items():
                new_widget: Widget = widget_class(
                    catalogue_id=catalogue_id,
                    row=get_or_default("row", properties),
                    col=get_or_default("col", properties),
                    width=get_or_default("width", properties),
                )

                new_widget.save()
                not_in_versions = get_or_default("not_in_versions", properties)
                if len(not_in_versions) > 0:
                    description: str
                    for description in not_in_versions:
                        new_widget.not_in_versions.add(
                            SessionVersion.objects.get(catalogue_id=description)
                        )

                new_widget.save()
                pages = properties["pages"]
                page_catalogue_id: str
                for page_catalogue_id in pages:
                    new_widget.pages.add(
                        Page.objects.get(catalogue_id=page_catalogue_id)
                    )

                if key in prop_map:
                    for prop_key, value in prop_map[key].items():
                        # TODO: Make this assignment more variable (especially for List[Type] szenarios). Currently, it is only possible to premap atomic types
                        if value in [str, int, float]:
                            new_widget.__setattr__(prop_key, properties[prop_key])
                        elif value == MetaFilterWidgetStructure:
                            structure = MetaFilterWidgetStructure(
                                properties[prop_key], -1
                            )
                            structure.parse()
                            new_widget.__setattr__(prop_key, structure.stringify())
                        else:
                            raise NotImplementedError()
                print(
                    f"Created new widget {new_widget.catalogue_id} (Type={new_widget.widget_type}, Row={new_widget.row}, Col={new_widget.col})"
                )
                new_widget.save()
                got.append(new_widget)

    return got
