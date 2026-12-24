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

    <Head>
      <PageMeta v-if="!sessionStore.hardSessionFail" />
    </Head>
    <NuxtLoadingIndicator />
    <NuxtRouteAnnouncer />
    <HardSessionFail v-if="sessionStore.hardSessionFail" />
    <main role="main" class="container-fluid"
      :class="{ 'rtl': sessionStore.session && sessionStore.session.isLanguageRtl }" v-else>
      <DarkMode />

      <div class="row">
        <div class="d-none d-xl-block col-xl-3">
        </div>
        <div class="col-12 col-xl-9 col-xxl-6">
          <MainNavigation />
          <LogoContainer />
          <Navigation />
        </div>
      </div>
      <div class="row">
        <div class="d-none d-xl-block col-xl-3">
          <div class="mb-3 sticky-top">
            <div class="row">
              <div class="col-12 col-xxl-11">
                <SideNavigation />
              </div>
              <div class="col-xxl-1" />
            </div>
          </div>
        </div>
        <div class="col-12 col-xl-9 col-xxl-6">
          <div class="page position-relative top-40 p-3 " v-if="sessionStore.session">
            <RenderField />
          </div>
          <div class="text-center">
            <div id="ad-slot-1" class="ad-container test-container">
              <!-- See ADR-0034 -->
            </div>
          </div>
        </div>
      </div>

    </main>
  </div>
</template>
<script lang="ts" setup>
import { navigateTo, useLoadingIndicator } from "nuxt/app";
import { computed, onMounted, watch } from "vue";
import { useRoute } from "vue-router";
import { useSessionStore } from "../../states/session";
import PageMeta from "../../components/PageMeta.vue";
import MainNavigation from "../../components/MainNavigation.vue";
import Navigation from "../../components/Navigation.vue";
import { EntryPointEnum } from "../../sdk";
import SideNavigation from "../../components/SideNavigation.vue";
import LogoContainer from "../../components/LogoContainer.vue";
import DarkMode from "../../components/DarkMode.vue";
import HardSessionFail from "../../components/HardSessionFail.vue";

const { start, finish } = useLoadingIndicator()
const router = useRoute();
const lang: string = router.params.lang as string;
const id: string | null = (router.params.resultId as string) ?? null;

const sessionStore = useSessionStore();
onMounted(async () => {
  if (!lang) {
    // TODO: Make this more intelligent
    navigateTo("/en", {
      redirectCode: 301,
      replace: true,
    });
  } else {
    if (!sessionStore.session) {
      await sessionStore.createSession(lang, EntryPointEnum.Startpage, id);
    }
    if (sessionStore.session) {
      setTimeout(() => {
        sessionStore.containerVisible = document.querySelector("#ad-slot-1").getBoundingClientRect().height > 0
        sessionStore.updateSession(sessionStore.session.version, false)
      }, 1000)
    }
  }
});

const loading = computed(() => sessionStore.isLoading)

watch(loading, (value) => {
  if (value) {
    start({ force: true })
  } else {
    finish({ force: true })
  }
})
</script>
<style lang="scss">
@import "../../style/variables.scss";

.rtl {
  direction: rtl;
}


body[data-bs-theme='dark'] {
  .page {
    background-color: $page-bg-dark;
  }
}

body[data-bs-theme='light'] {

  .page {
    background-color: #ffffff;
    padding: 1em;
    color: black;
  }
}

.test-container {
  width: 728px;
  height: 90px;
  margin: 0 auto;
  margin-top: 0px;
  margin-top: 1em;
}
</style>