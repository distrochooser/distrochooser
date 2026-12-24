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
        <h1 class="mb-3">
            <LanguageTranslation translation-key="feedback-page-title" />
        </h1>
        <div class="mb-3 alert alert-info">
            <Icon name="ion:chatbubbles-sharp" class="align-middle me-1"></Icon>
            <span class="align-middle">
                <LanguageTranslation translation-key="feedback-page-help" />
            </span>
        </div>
        <div class="card mb-3" v-for="(feedback, key) in sessionStore.givenFeedbackList" :key="key">

            <div class="card-header" :class="{ 'text-bg-danger': feedback.isBug }">
                <LanguageTranslation :translation-key="'feedback-page-' + (feedback.isBug ? 'bug' : 'feedback')" />
            </div>
            <div class="card-body">
                <div>
                    <figure class="mb-0">
                        <blockquote class="blockquote">
                            <p>{{ feedback.text }}</p>
                        </blockquote>
                        <figcaption class="blockquote-footer mb-0">
                            <a
                                :href="sessionStore.session.baseUrl + '/' + feedback.session.resultId + '/' + feedback.session.languageCode">
                                {{ feedback.session.resultId }}
                            </a>, {{ feedback.session.started.toLocaleDateString() }}
                        </figcaption>
                    </figure>
                </div>

                <hr v-if="feedback.feedback" />
                <div class="mt-3" v-if="feedback.feedback">
                    {{ feedback.feedback }}
                </div>
            </div>
        </div>
    </div>
</template>
<script setup lang="ts">
import { onMounted } from 'vue';
import { EntryPointEnum } from '../../../sdk';
import { useSessionStore } from '../../../states/session';
import { getExternalLink } from '../../../util/links';
import Language from '../../../components/Language.vue';

declare module 'nuxt/app' {
    interface NuxtLayouts {
        'custom': unknown
    }
}
// ---cut---
definePageMeta({
    layout: 'page',
    entryPoint: EntryPointEnum.Feedback
})

const sessionStore = useSessionStore()


onMounted(async () => {
    sessionStore.getPublicGivenFeedback()
})
</script>