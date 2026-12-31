<!--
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
-->
<template>
  <div class="row mb-2" v-if="sessionStore.session">
    <div class="dropdown d-xl-none col-6">
      <button class="btn btn-secondary dropdown-toggle w-100 mt-2" type="button" data-bs-toggle="dropdown"
        aria-expanded="false">
        <LanguageTranslation translation-key="project-information" />
      </button>
      <ul class="dropdown-menu w-100">
        <NuxtLink class="dropdown-item" to="/">
          <LanguageTranslation translation-key="btn_prev_page" />
        </NuxtLink>
        <li v-for="(page, index) in pages" v-bind:key="index">
          <NuxtLink class="dropdown-item" :to="page.link">
            <LanguageTranslation :translation-key="page.translationKey" />
          </NuxtLink>
        </li>
      </ul>
    </div>
    <div class="dropdown d-xl-none col-6">
      <button class="btn btn-secondary dropdown-toggle w-100 mt-2" type="button" data-bs-toggle="dropdown"
        aria-expanded="false">
        <LanguageTranslation translation-key="LANGUAGE" />
      </button>
      <Language />
    </div>

    <div class="col-sm-12 text-center mt-2 d-none d-xl-block"
      :class="{ 'col-xl-12': !sessionStore.session.isTranslationModeEnabled, 'col-xl-7': sessionStore.session.isTranslationModeEnabled }">
      <div class="btn-group mt-2" role="group" aria-label="Navigation">
        <NuxtLink type="button" v-for="(page, index) in pages" v-bind:key="index" :to="page.link" class="btn">
          <LanguageTranslation :translation-key="page.translationKey" />
        </NuxtLink>
        <div class="btn-group" role="group">
          <button type="button" class="btn dropdown-toggle" data-bs-toggle="dropdown" aria-expanded="false">
            <LanguageTranslation translation-key="LANGUAGE" />
          </button>
          <Language />
        </div>
        <!-- Desktop translate switch -->
        <div class="form-check form-switch mt-2 ms-2 text-center d-none d-sm-block"
          v-if="sessionStore.session.isTranslationModeEnabled">
          <input class="form-check-input" type="checkbox" role="switch" id="toggle-translation-mode"
            v-model="sessionStore.isTranslating">
          <label class="form-check-label" for="toggle-translation-mode">
            <LanguageTranslation translation-key="IN_TRANSLATION_MODE" />
          </label>
        </div>
      </div>
    </div>
    <!-- Mobile translate switch -->
    <div class="" v-if="sessionStore.session && sessionStore.session.isTranslationModeEnabled">
      <div class="row form-check form-switch mt-3 ms-2 text-center">
        <div class="col-1">
          <input class="form-check-input" type="checkbox" role="switch" id="toggle-translation-mode"
            v-model="sessionStore.isTranslating">
        </div>
        <div class="col-11 text-center">
          <label class="form-check-label" for="toggle-translation-mode">
            <LanguageTranslation translation-key="IN_TRANSLATION_MODE" />
          </label>
        </div>
      </div>
    </div>
  </div>

</template>
<script setup lang="ts">
import { computed } from 'vue';
import { useSessionStore } from '../states/session';
import Language from './Language.vue';


const sessionStore = useSessionStore();

const pages = computed(() => {
  return sessionStore.session ? [{
    link: !sessionStore.isTranslating ? '/pages/about/' + sessionStore.session.languageCode : null,
    translationKey: "About"
  },
  {
    link: !sessionStore.isTranslating ? '/pages/glossary/' + sessionStore.session.languageCode : null,
    translationKey: "glossary-page-title"
  },
  {
    link: !sessionStore.isTranslating ? '/pages/glossary/' + sessionStore.session.languageCode : null,
    translationKey: "feedback-page-title"
  },
  {
    link: !sessionStore.isTranslating ? '/pages/contact/' + sessionStore.session.languageCode : null,
    translationKey: "CONTACT"
  },
  {
    link: !sessionStore.isTranslating ? '/pages/privacy/' + sessionStore.session.languageCode : null,
    translationKey: "PRIVACY"
  },

  ] : []
})

</script>
<style lang="scss" scoped></style>