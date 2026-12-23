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
  <div
    :class="'row ' + (choosableToCompare != null ? 'row border border-info rounded-end rounded-start pt-4 ps-1 pb-0 mb-2 pe-1' : '')">
    <div class="col">
      <div class="card mb-4">
        <div class="card-body choosable-body" :style="styling">
          <div class="card-text">
            <div class="row">
              <div class="col-8">
                <span class="choosable-position badge align-middle" :style="invertedStyling">
                  {{ position }}
                </span>
                <span class="ms-1 d-block-inline align-middle ">
                  <b>{{ props.choosable.name }}</b>
                </span>
                <div class="mb-1 mt-1">
                  <LanguageTranslation :translation-key="props.choosable.catalogueId + '-description'" />
                </div>
                <div>
                  <ChoosableMeta :metaKey="key" :metaValue="value" :choosable="props.choosable" :all="all"
                    v-for="(key, value, index) in props.choosable.meta" :key="index" />
                </div>
              </div>
              <div class="col-4 align-end" v-if="others.length > 0">
                <select class="form-control form-select-sm" v-model="choosableToCompare">
                  <option selected :value="null">
                    <LanguageTranslation translation-key="compare-with" />
                  </option>
                  <option v-for="(choosable, key) in props.others" :key="key" :value="choosable">{{ choosable.name }}
                  </option>
                </select>
                <div class="mt-3" v-if="choosableToCompare !== null">
                  <button type="button" class="btn btn-danger btn-sm align-middle"
                    v-on:click.prevent="onComparisonClose()">
                    <Icon name="ion:close" class="align-middle" />
                    <span class="align-middle ms-1">
                      <LanguageTranslation translation-key="hide" />
                    </span>
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div class="card-body p-0 pb-0" v-if="props.choosable.assignments.length > 0">
          <div class="row g-0">
            <div :class="assignmentListWidth">
              <AssignmentList :choosable="props.choosable" :coloring="'list-group-item-success'"
                :assignment-type="AssignmentTypeEnum.Positive" />
            </div>
            <div :class="assignmentListWidth">
              <AssignmentList :choosable="props.choosable" :coloring="'list-group-item-danger'"
                :assignment-type="AssignmentTypeEnum.Negative" />

              <AssignmentList :choosable="props.choosable" :coloring="'list-group-item-danger'"
                :assignment-type="AssignmentTypeEnum.Blocking" />
            </div>
            <div :class="assignmentListWidth">
              <AssignmentList :choosable="props.choosable" :coloring="''"
                :assignment-type="AssignmentTypeEnum.Neutral" />
            </div>
          </div>
        </div>
      </div>
    </div>
    <div class="col" v-if="choosableToCompare">
      <RankedChoosable v-if="choosableToCompare" :choosable="choosableToCompare" :others="[]" :all="[]"
        :on-comparison-close="onComparisonClose" :force-wide-list="true" />
    </div>
  </div>

</template>
<script setup lang="ts">
import { AssignmentTypeEnum, type RankedChoosable } from "../../sdk";
import ChoosableMeta from "./rankedchoosable/ChoosableMeta.vue";
import { computed, ref } from "vue";
import AssignmentList from "../AssignmentList.vue";

interface RankedChoosableProps {
  choosable: RankedChoosable;
  others: RankedChoosable[];
  all: RankedChoosable[];
  forceWideList?: boolean;
}

const props = defineProps<RankedChoosableProps>();

const choosableToCompare = ref<RankedChoosable | null>(null)

const assignmentListWidth = computed(() => props.forceWideList || choosableToCompare.value !== null ? 'col-12' : 'col-12 col-xl-4')

const styling = computed(() => 'background-color: ' +
  props.choosable.bgColor +
  '; ' +
  'color: ' +
  props.choosable.fgColor)

const invertedStyling = computed(() => 'background-color: ' +
  props.choosable.fgColor +
  '; ' +
  'color: ' +
  props.choosable.bgColor)

const isTieWithPrevious = computed(() => {
  const index = props.all.indexOf(props.choosable)
  if (index === 0) {
    return false
  }
  if (props.all.length == 0) {
    return false;
  }
  const previous = props.all[index - 1]
  return previous.rank === props.choosable.rank
})

const position = computed(() => {
  // the position is calculated client sided, as some choosables might not be in the list depending on the  view settings
  const prefix = isTieWithPrevious.value ? "=" : ""
  let rankMap = []
  props.all.forEach(c => {
    if (rankMap.indexOf(c.rank) === -1) {
      rankMap.push(c.rank)
    }
  })
  const position = rankMap.indexOf(props.choosable.rank) + 1
  return `${prefix}${position}.`
})

const onComparisonClose = () => {
  choosableToCompare.value = null
}
</script>

<style lang="scss" scoped>
.choosable-position {
  display: inline-flex;
  vertical-align: center;
}

.choosable-body {
  z-index: 99999;
}
</style>