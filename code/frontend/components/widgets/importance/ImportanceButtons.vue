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
    <div class="importance-options mt-1">
        <span class="d-block mb-1" v-on:click="() => {
            isImportant = !isImportant;
            registerWeightChange(isImportant, hasNegativeHandlingActive)
        }">
            <Icon :title="showedTooltip" class="align-middle weight-ribbon" :class="{ 'marked-important': isImportant }"
                :name="showedIcon">
            </Icon>
            <span class="align-middle ms-1">
                {{ showedTooltip }}
            </span>
        </span>
        <span class="d-block" v-on:click="() => {
            hasNegativeHandlingActive = !hasNegativeHandlingActive;
            registerWeightChange(isImportant, hasNegativeHandlingActive)
        }">
            <Icon :title="showedTooltipNegativeHandling" class="align-middle negative-handling"
                :class="{ 'negative-handling-active': hasNegativeHandlingActive }" :name="showedIconNegativeHandling" />

            <span class="align-middle ms-1">
                {{ showedTooltipNegativeHandling }}
            </span>
        </span>
    </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue';
import type { Facette } from '../../../sdk/models/Facette';
import { useSessionStore } from '../../../states/session';

interface SomethingWeighted {
    weight: number;
    negativeHandlingActive: boolean;
}

interface ImportanceProps {
    initialState: () => SomethingWeighted | null;
    registerWeightChange: (importanceValue: boolean, hasNegativeHandlingActive: boolean) => {};
}

const props = defineProps<ImportanceProps>();
const store = useSessionStore();

const isImportant = ref(false)
const hasNegativeHandlingActive = ref(false)

onMounted(() => {
    const initial = props.initialState()

    hasNegativeHandlingActive.value = initial ? initial.negativeHandlingActive : false
    isImportant.value = initial ? initial.weight > 0 : false
})

const showedIcon = computed(() => isImportant.value ? 'ion:ribbon' : 'ion:ribbon-outline');
const showedTooltip = computed(() => isImportant.value ? store.__i("marked_weight") : store.__i("mark_weight"))


// See ADR-0035
const showedIconNegativeHandling = computed(() => hasNegativeHandlingActive.value ? 'ion:stop-circle' : 'ion:stop-circle-outline');
const showedTooltipNegativeHandling = computed(() => hasNegativeHandlingActive.value ? store.__i("negative_handling_active") : store.__i("negative_handling"))



</script>
<style lang="scss" scoped>
@import "../../../style/variables.scss";

.weight-ribbon,
.negative-handling {
    cursor: pointer;

    &.marked-important {
        animation: tilt-shaking 0.2s linear;
        color: $more-weight-color;
    }


    &.negative-handling-active {
        animation: tilt-shaking 0.2s linear;
        color: $negative-handling-active-color;
    }
}

.importance-options {
    font-size: smaller;
    cursor: pointer;
}
</style>