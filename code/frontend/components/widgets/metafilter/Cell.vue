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
    <div class="mb-1">
        <label :for="id" class="form-label" :class="{ 'fw-bold': formValue }">
            <LanguageTranslation :translation-key="id" />
        </label>
        <div class="input-group" v-if="type == 'select' || type === 'singleSelect'">
            <select class="form-select" :multiple="type !== 'singleSelect'" :id="id"
                v-on:change="updateValue($event, type)">
                <option value="" v-if="type === 'singleSelect'">-</option>
                <option v-for="key in argKeys" :key="key" :value="key"
                    :selected="formValue.indexOf(key.toString()) !== -1">
                    {{ translateSelectValue(arg[key]) }}
                </option>
            </select>
        </div>
        <div class="form-check" :class="{ 'fw-bold': formValue.length > 0 }"
            v-else-if="type === MetaFilterType.checkbox || type === MetaFilterType.radio">
            <input :value="formValue.length > 0 ? formValue[0] : ''" class="form-check-input" :type="type" :id="id"
                v-on:change="updateValue($event, type)" :checked="formValue.length > 0">
            <label class="form-check-label" :for="id">
                <LanguageTranslation :translation-key="id" />
            </label>
        </div>

        <div class="mb-3" :class="{ 'fw-bold': formValue.length > 0 }" v-else>
            <div class="input-group">
                <input type="number" class="form-control" :id="id" :value="formValue.length > 0 ? formValue[0] : ''"
                    v-on:change="updateValue($event, type)">
            </div>
        </div>
        <div class="form-text" v-if="type.indexOf('elect') !== -1">
            <Icon name="ion:funnel" class="align-middle" />
            <span class="align-middle ms-1">
                <LanguageTranslation translation-key="metafilter-cell-value-source" />
            </span>
            <ImportanceButtons v-if="formValue.length > 0" :initial-state="initialWeight"
                :register-weight-change="registerWeightChange" />
        </div>
    </div>
</template>
<script lang="ts" setup>
import { useSessionStore } from '../../../states/session';
import { onMounted, ref } from 'vue';
import type { MetaFilterWidget } from '../../../sdk';
import ImportanceButtons from '../importance/ImportanceButtons.vue';

interface MetaFilterCellProps {
    cellString: string;
    widget: MetaFilterWidget;
}

enum MetaFilterType {
    number = "number",
    radio = "radio",
    checkbox = "checkbox",
    select = "select",
    singleSelect = "singleSelect"
}

const props = defineProps<MetaFilterCellProps>();

const type = ref<MetaFilterType>(MetaFilterType.number)
const id = ref<string>("")
const argName = ref<string>("")
const arg = ref({})
const formValue = ref<string[]>([])
const argKeys = ref<string[]>([])
onMounted(() => {
    // set up properties
    const parts = props.cellString.split('.')
    type.value = MetaFilterType[parts[0]]
    id.value = parts[1]
    argName.value = parts[3]
    arg.value = props.widget.options[argName.value]
    argKeys.value = arg.value ? Object.keys(arg.value).sort(sortFunction) : []

    const raw = store.metaValues.find(m => m.key == id.value)?.value
    if (raw) {
        if (type.value == MetaFilterType.select || type.value == MetaFilterType.singleSelect) {
            formValue.value = raw.split(",")
        } else {
            formValue.value = [raw]
        }
    }
})


const sortFunction = (a: string, b: string) => {
    return a.localeCompare(b)
}


const getValue = (el: HTMLInputElement, type: MetaFilterType): string => {
    if (el === null) {
        return null
    }
    return type == MetaFilterType.number ? el.value : "" + el.checked;
}
const store = useSessionStore();

/**
 * Attempt to translate a value to display it in a select
 * If there is nothing to translate (as there is no suitable translation), the original is returned
 * If there is no space, we expect it's an atomic value not desired to be translated
 * 
 * @param key the text to translate
 */
const translateSelectValue = (key: string) => {
    if (key.indexOf(" ") == -1) {
        return store.__i(key)
    }
    const parts = key.split(" ")
    let result = ""
    let translatedPartsCount = 0
    parts.forEach(p => {
        const translation = store.__i(p)
        // __i -> lowercase key
        if (translation.toLowerCase() !== p.toLocaleLowerCase()) {
            result += `${translation} `
            translatedPartsCount += 1
        } else {
            result += `${p} `
        }
    })
    if (translatedPartsCount === 0) {
        return key
    }
    return result
}

const updateValue = async (e: Event, type: MetaFilterType) => {
    const el = (e.target as HTMLInputElement)

    const key = el.getAttribute("id")
    const oldId = store.metaValues.filter(m => m.key == key).map(m => m.id)
    if (type == MetaFilterType.select || type == MetaFilterType.singleSelect) {
        let value = (e.target as HTMLSelectElement).selectedOptions
        if (value.length == 0) {
            formValue.value = []
            removeMetaValue(oldId)
        } else {
            let metaFilterValues = []
            for (let i = 0; i < value.length; i++) {
                const filterValue = value[i].value
                if (filterValue) {
                    metaFilterValues.push(filterValue)
                }
            }
            if (metaFilterValues.length > 0) {
                formValue.value = metaFilterValues
                store.updateMetaFilterArgs(key, metaFilterValues, store.currentPage.id, localImportance.value, localNegativeHandlingActive.value)
            } else {
                removeMetaValue(oldId)
            }
        }
    }
    else {
        let value = getValue(el, type)
        /**
         * In case of checkboxes or radio buttons, in case the value is not true -> remove it from store entirely
         */
        if (type == MetaFilterType.checkbox || type == MetaFilterType.radio) {
            const boolValue = value == "true";
            if (!boolValue) {
                store.removeMetaFilterArg(oldId)
                formValue.value = []
                return
            }
        }
        /** 
         * Fallback for non-checkbox/ radio elements, just update the value, if any. 
         * Otherwise, get rid of it entirely
         */
        if (value.length == 0) {
            removeMetaValue(oldId)
            formValue.value = []
        } else {
            await store.updateMetaFilterArgs(key, [value], store.currentPage.id, localImportance.value, localNegativeHandlingActive.value)
            formValue.value = [value]
        }
    }
}


const localImportance = ref(false)
const localNegativeHandlingActive = ref(false)

const initialWeight = () => {
    const matches = store.metaValues.find(s => s.key == id.value)
    if (!matches) {
        return null
    }
    return {
        negativeHandlingActive: matches.negativeHandlingActive,
        weight: matches.weight
    }
}

const removeMetaValue = (oldId: number[]) => {
    localImportance.value = false
    localNegativeHandlingActive.value = false
    store.removeMetaFilterArg(oldId)
    formValue.value = []
}


const registerWeightChange = async (isImportant: boolean, hasNegativeHandlingActive: boolean) => {
    const currentValue = store.metaValues.find(s => s.key == id.value)
    if (!currentValue) {
        console.debug("Bailing out from weight change")
        return;
    }
    localImportance.value = isImportant
    localNegativeHandlingActive.value = hasNegativeHandlingActive

    await store.removeMetaFilterArg(currentValue.id)
    await store.updateMetaFilterArgs(currentValue.key, formValue.value, store.currentPage.id, isImportant, hasNegativeHandlingActive)
};



</script>