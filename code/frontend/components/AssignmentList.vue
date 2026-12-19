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
    <div :class="'list-group-item ps-2 pb-2 ' + activeColoring"
        v-for="(key, index) in props.choosable.assignments.filter(a => a.assignmentType == assignmentType)"
        :key="index">

        <Assignment :display-weigth="true" :assignment="key" :key="index" :query-choosables="false" :facette="null"
            :negative-handling-active="props.choosable.negativeHandlingActive" :choosable="props.choosable" />
    </div>
</template>
<script lang="ts" setup>
import { computed } from 'vue';
import { AssignmentTypeEnum, type RankedChoosable } from '../sdk';
import Assignment from './widgets/facettes/Assignment.vue';
import { useSessionStore } from '../states/session.ts';


interface AssignmentListProps {
    choosable: RankedChoosable;
    assignmentType: AssignmentTypeEnum;
    coloring: string;
}

const store = useSessionStore()
const activeColoring = computed(() => store.redGreenDeficiency ? "" : props.coloring)

const props = defineProps<AssignmentListProps>();

</script>
