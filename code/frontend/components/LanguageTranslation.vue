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
  <span v-on:click="toggleEditing($event)"
    :class="{ 'needs-translation': sessionStore.isTranslating && isUntranslated, 'hover-translation': sessionStore.isTranslating }">
    <span v-for="(value, key) in computedValueWithGlossary" :key="key">
      <span v-if="value.type == 'text'">{{ value.content }}</span>
      <span href="#" @click="showGlossaryEntry(value.content)" v-else>
        <span class="glossary-entry" :title="sessionStore.__i(value.replacement)">{{ value.content
          }}</span>
      </span>
      <GlossaryCard v-if="shownGlossaryEntries.indexOf(value.content) !== -1" :glossary-entry="value"
        :on-close="(key) => hideGlossaryEntry(key)" />
    </span>
    <span class="fs-6 top-0 start-100 translate-middle badge rounded-pill bg-warning translation-tooltip"
      v-if="sessionStore.isTranslating && proposals.length > 0">
      <Icon name="ion:chatbubbles-sharp"></Icon> {{ proposals.length }}
    </span>
    <span class="fs-6 top-0 start-100 translate-middle badge rounded-pill bg-success translation-tooltip"
      v-if="sessionStore.isTranslating && isAdded">
      <Icon name="ion:cloud-done"></Icon>
    </span>
  </span>
  <TranslationEditor v-if="isEditing" :translation-key="translationKey" :on-close="() => closeEdit()" />
</template>
<script lang="ts" setup>
import { computed, ref, watch } from 'vue';
import { useSessionStore } from '../states/session';
import TranslationEditor from './TranslationEditor.vue';
import { getTextParts } from '../util/texts.ts';
import GlossaryCard from './GlossaryCard.vue';

interface TranslationProps {
  translationKey: string;
  noClicks?: boolean;
}

const sessionStore = useSessionStore();
const props = defineProps<TranslationProps>();
const computedValue = computed(() => sessionStore.__i(props.translationKey))

const shownGlossaryEntries = ref<string[]>([])

const showGlossaryEntry = (key: string) => {
  if (props.noClicks) {
    return;
  }
  shownGlossaryEntries.value.push(key)
}
const hideGlossaryEntry = (key: string) => {
  shownGlossaryEntries.value = shownGlossaryEntries.value.filter(v => v !== key)
}

const computedValueWithGlossary = computed(() => {
  let parts = getTextParts(computedValue.value, null)
  if (sessionStore.session.glossary.length == 0) {
    return parts
  }
  let finalParts = []
  parts.forEach(part => {
    if (part.type == "text") {
      for (const entry of sessionStore.session.glossary) {
        if (part.content.toLowerCase().indexOf(entry.key.toLowerCase()) !== -1) {
          const newParts = getTextParts(part.content, new RegExp(entry.key, "g"))
          if (newParts.length > 0) {
            finalParts.push(...newParts.map(v => {
              if (v.type === "match") {
                v.replacement = entry.value
              }
              return v
            }))
          } else {
            finalParts.push(part)
          }
        } else {
          finalParts.push(part)
        }
      }
    }
  })

  return finalParts
})

const isAdded = computed(() => sessionStore.languageFeedback.filter(l => l.session == sessionStore.session.id && l.languageKey == props.translationKey).length != 0)
const isEditing = ref(false);
const closeEdit = () => {
  isEditing.value = false
  sessionStore.isTranslationOpen = false
}

const proposals = computed(() => sessionStore.languageFeedback.filter(f => f.languageKey == props.translationKey && (f.voterId != sessionStore.getVoterId())))

const toggleEditing = (e: MouseEvent) => {
  if (sessionStore.isTranslating && sessionStore.session && !sessionStore.isTranslationOpen) {
    e.preventDefault()
    e.stopPropagation()
    e.stopImmediatePropagation()
    isEditing.value = !isEditing.value
    sessionStore.isTranslationOpen = true
  }
}


const isUntranslated = computed(() => sessionStore.missingLanguageValues.indexOf(props.translationKey) !== -1 || typeof sessionStore.session.languageValues[props.translationKey] === "undefined");

watch(computedValue, value => {
  if (!sessionStore.session) {
    return
  }
  if (typeof sessionStore.session.languageValues[props.translationKey] != "undefined" && computedValue.value == props.translationKey && sessionStore.missingLanguageValues.indexOf(props.translationKey) == -1) {
    sessionStore.addMissingLanguageValue(props.translationKey)
  }
  if (computedValue.value != props.translationKey && sessionStore.missingLanguageValues.indexOf(props.translationKey) != -1) {
    sessionStore.removeMissingLanguageValue(props.translationKey)
  }
}, { deep: true, immediate: true })
</script>
<style lang="scss" scoped>
@import "../style/variables.scss";

.needs-translation {
  border-bottom: 1px dotted $missing-language-color;
}

.hover-translation {
  cursor: crosshair;
}

.translation-tooltip {
  font-size: small !important;
  display: inline-table;
}

.glossary-entry {
  border-bottom: 1px dotted $primary;
  text-decoration: none;
  cursor: help;

  span {
    text-decoration: none;
  }
}

.glossary-card {
  z-index: 10000000;
  position: fixed;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);

  .card-link {
    width: 100%;
    text-align: center;
    display: block;
  }
}
</style>