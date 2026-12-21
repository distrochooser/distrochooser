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
    <div class="mb-3">
        <div v-if="['radio', 'checkbox', 'select', 'singleSelect'].indexOf(type) == -1">
            <label :for="id" class="form-label" :class="{ 'fw-bold': storedFormValue }">
                <LanguageTranslation :translation-key="id" />
            </label>
            <input :value="formValue.length > 0 ? formValue[0] : ''" class="form-control" :type="type" :id="id"
                v-on:change="updateValue($event, type)">
        </div>

        <div v-else-if="type == 'select'">
            <label :for="id" class="form-label">
                <LanguageTranslation :translation-key="id" />
            </label>
            <select class="form-select" multiple="true" :id="id" v-on:change="updateValue($event, type)">
                <option v-for="key in argKeys" :key="key" :value="key"
                    :selected="formValue.indexOf(key.toString()) !== -1">
                    {{ arg[key] }}
                </option>
            </select>
        </div>

        <div v-else-if="type == 'singleSelect'">
            <label :for="id" class="form-label">
                <LanguageTranslation :translation-key="id" />
            </label>
            <select class="form-select" :id="id" v-on:change="updateValue($event, type)">
                <option value="">-</option>
                <option v-for="key in argKeys" :key="key" :value="key"
                    :selected="formValue.indexOf(key.toString()) !== -1">
                    {{ translateSelectValue(arg[key]) }}
                </option>
            </select>
        </div>

        <div v-else class="form-check">
            <label class="form-check-label" :for="id" :class="{ 'fw-bold': storedFormValue }">
                <LanguageTranslation :translation-key="id" />
            </label>
            <input v-on:change="updateValue($event, type)" :checked="formValue.length > 0" class="form-check-input"
                :type="type" :id="id">
        </div>
    </div>
</template>
<script lang="ts" setup>
import { useState } from 'nuxt/app';
import { useSessionStore } from '../../../states/session';
import { computed, useTemplateRef, type ComputedRef } from 'vue';
import type { MetaFilterWidget } from '../../../sdk';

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

const type: ComputedRef<MetaFilterType> = computed<MetaFilterType>(() => MetaFilterType[props.cellString.split('.')[0]])
const id: ComputedRef<string> = computed(() => props.cellString.split('.')[1])
const argName: ComputedRef<string> = computed(() => props.cellString.split('.')[3])
const arg = computed(() => props.widget.options[argName.value])
const formValue = useState<string[]>(props.cellString, () => [])
const storedFormValue = computed(() => store.metaValues.find(m => m.key == id.value)?.value)

const sortFunction = (a: string, b: string) => {
    const areNumbers = !isNaN(parseFloat(a)) && !isNaN(parseFloat(b))
    console.log(a, b)
    return a.localeCompare(b)
}

const argKeys = computed(() => Object.keys(arg.value).sort(sortFunction))

const getValue = (el: HTMLInputElement, type: MetaFilterType): string => {
    if (el === null) {
        return null
    }
    return type == MetaFilterType.number || MetaFilterType.range ? el.value : "" + el.checked;
}
const store = useSessionStore();

const translateSelectValue = (key: string) => {
    if (key.indexOf(" ") == -1) {
        return store.__i(key)
    }
    const parts = key.split(" ")
    const value = parts[0]
    const translationId = parts[1]
    const translation = store.__i(translationId)
    return `${value}  ${translation}`
}


const updateValue = async (e: Event, type: MetaFilterType) => {
    const el = (e.target as HTMLInputElement)

    const key = el.getAttribute("id")
    const oldId = store.metaValues.filter(m => m.key == key).map(m => m.id)
    if (type == MetaFilterType.select || type == MetaFilterType.singleSelect) {
        let value = (e.target as HTMLSelectElement).selectedOptions
        if (value.length == 0) {
            formValue.value = []
            store.removeMetaFilterArg(oldId)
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
                store.updateMetaFilterArgs(key, metaFilterValues, store.currentPage.id)
            } else {
                store.removeMetaFilterArg(oldId)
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
                return
            }
        }
        /** 
         * Fallback for non-checkbox/ radio elements, just update the value, if any. 
         * Otherwise, get rid of it entirely
         */
        if (value.length == 0) {
            console.log(oldId)
            await store.removeMetaFilterArg(oldId)
            formValue.value = []
        } else {
            await store.updateMetaFilterArgs(key, value, store.currentPage.id)
            formValue.value = [value]
        }
    }
}


</script>