<!--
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
-->
<template>
  <div>
    <div v-for="(widget, index) in store.currentWidgets.filter((w) => w.row == props.row)" :key="index"
      :class="'col col-' + widget.width">
      <NavigationWidget v-if="widget.widgetType == 'NavigationWidget' && isShown(widget.notInVersions)"
        :widget="widget" />
      <FacetteSelectionWidget v-if="widget.widgetType == 'FacetteSelectionWidget' && isShown(widget.notInVersions)"
        :checkbox="true" :widget="widget" />
      <FacetteSelectionWidget v-if="widget.widgetType == 'FacetteRadioSelectionWidget' && isShown(widget.notInVersions)"
        :checkbox="false" :widget="widget" />
      <ResultListWidget v-if="widget.widgetType == 'ResultListWidget' && isShown(widget.notInVersions)"
        :widget="widget" />
      <ResultShareWidget v-if="widget.widgetType == 'ResultShareWidget' && isShown(widget.notInVersions)"
        :widget="widget" />
      <HTMLWidget v-if="widget.widgetType == 'HTMLWidget' && isShown(widget.notInVersions)" :widget="widget" />
      <SessionVersionWidget v-if="widget.widgetType == 'SessionVersionWidget' && isShown(widget.notInVersions)"
        :widget="widget" />
      <MetaFilterWidget v-if="widget.widgetType == 'MetaFilterWidget' && isShown(widget.notInVersions)"
        :widget="widget" />
      <FeedbackWidget v-if="widget.widgetType == 'FeedbackWidget' && isShown(widget.notInVersions)" :widget="widget" />
      <OldVersionWidget v-if="widget.widgetType == 'OldVersionWidget' && isShown(widget.notInVersions)" />
      <ResultListFilterConfigWidget
        v-if="widget.widgetType == 'ResultListFilterConfigWidget' && isShown(widget.notInVersions)" />
    </div>
  </div>
</template>

<script setup lang="ts">
import { useSessionStore } from "../states/session";
import FacetteSelectionWidget from "./widgets/FacetteSelectionWidget.vue";
import NavigationWidget from "./widgets/NavigationWidget.vue";
import ResultListWidget from "./widgets/ResultListWidget.vue";
import ResultShareWidget from "./widgets/ResultShareWidget.vue";
import HTMLWidget from "./widgets/HTMLWidget.vue";
import SessionVersionWidget from "./widgets/SessionVersionWidget.vue";
import MetaFilterWidget from "./widgets/MetaFilterWidget.vue";
import FeedbackWidget from "./widgets/FeedbackWidget.vue";
import OldVersionWidget from "./widgets/OldVersionWidget.vue";
import ResultListFilterConfigWidget from "./widgets/ResultListFilterConfigWidget.vue";

interface WidgetWrapperProps {
  row: Number;
}

const props = defineProps<WidgetWrapperProps>();
const store = useSessionStore();
// The PageSerializer and therefore it's widget structure
// is heavily cached, so we do this on the client side.
const isShown = (widgetNotInVersions: number[]) => {
  if (!store.session.version || widgetNotInVersions.length == 0) {
    return true;
  }
  return widgetNotInVersions.indexOf(store.session.version) === -1
}
</script>