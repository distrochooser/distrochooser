<!--
distroc^oser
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
    <div style="z-index: 100000" class="card translation-window">
        <div class="card-body">
            <h5 class="card-title mb-3">
                Translation
            </h5>
            <div class="card-text">

                <ul class="list-group col">
                    <li class="list-group-item fs-6"><span class="badge text-bg-light me-2">{{
                        sessionStore.session.defaultLanguage }}</span>{{
                                sessionStore.session.defaultLanguageValues[props.translationKey] ?? props.translationKey }}
                    </li>
                    <li class="list-group-item text-center fs-3 pt-2">
                        <Icon name="ion:arrow-down-sharp"></Icon>
                    </li>
                    <li class="list-group-item fs-6"><span class="badge text-bg-dark me-2">{{
                        sessionStore.session.languageCode
                            }}</span> {{ computedValue }}</li>
                </ul>
                <form class="g-3 mt-3">
                    <h5 class="card-title mb-3" v-if="proposals.length > 0">
                        Other user suggestions
                    </h5>
                    <ul class="list-group list-group">
                        <li v-for="(item, index) in proposals" :key="index"
                            class="list-group-item d-flex justify-content-between align-items-start">
                            <div class="ms-2 me-auto">
                                <div class="fw-bold">
                                    <LanguageTranslation translation-key="language-proposal" />#{{ item.id }}
                                </div>
                                {{ item.value }}
                            </div>
                            <span class="badge bg-success rounded-pill me-1 vote-button"
                                v-on:click="vote(item.id, true)">
                                {{item.votes.filter((l => l.isPositive)).length}}x <Icon name="ion:thumbs-up-outline"
                                    </Icon></span>

                            <span class="badge bg-danger rounded-pill vote-button" v-on:click="vote(item.id, false)">
                                {{item.votes.filter((l => !l.isPositive)).length}}x <Icon
                                    name="ion:thumbs-down-outline"></Icon></span>
                        </li>
                    </ul>
                    <h5 class="card-title mb-3 mt-3">
                        Your suggestions
                    </h5>
                    <textarea rows="2" class="form-control" v-on:click.prevent.stop="() => { }"
                        v-on:change="provideFeedback">{{ computedValue }}</textarea>

                </form>
            </div>
        </div>
        <div class="card-footer">
            <a href="#" class="btn btn-primary" v-on:click.prevent.stop="props.onClose()">
                <Icon name="ion:save-outline"></Icon> Save
            </a>
        </div>
    </div>
</template>
<script setup lang="ts">
import { useSessionStore } from '../states/session';
import { computed, ref } from 'vue';

interface TranslationProps {
    translationKey: string;
    onClose: () => void
}
const props = defineProps<TranslationProps>();


const computedValue = computed(() => sessionStore.__i(props.translationKey))

const proposals = computed(() => sessionStore.languageFeedback.filter(f => f.languageKey == props.translationKey && (f.voterId != sessionStore.getVoterId())))

const sessionStore = useSessionStore();



const provideFeedback = async (e: Event) => {
    const newValue = (e.target as HTMLInputElement).value;
    await sessionStore.provideTranslation(props.translationKey, newValue);
}

const vote = (id: number, isPositive) => {
    sessionStore.voteForLanguageFeedback(id, isPositive)
}


</script>
<style lang="scss" scoped>
.translation-window {
    position: fixed;
    top: 5%;
    left: 33%;
    width: 33%;
}


.vote-button {
    cursor: pointer;
}
</style>