<template>
    <div class="row">
        <div class="col-12 col-sm-12">
            <div class="row mb-2">
                <div class="col">
                    <div class="card">
                        <div class="card-header">
                            <LanguageTranslation translation-key="GIVE_YOUR_FEEDBACK" />
                        </div>
                        <form class="card-body">
                            <div class="alert alert-info">
                                <Icon name="ion:arrow-graph-up-right" class="me-1 align-middle" />
                                <div class="align-middle d-inline">
                                    <b class="me-1">
                                        <LanguageTranslation translation-key="feedback_remark_bold" />
                                    </b>
                                    <span>
                                        <LanguageTranslation translation-key="feedback_remark" />
                                    </span>
                                    <div class="mt-2">
                                        <LanguageTranslation translation-key="feedback_discussion_options" />
                                    </div>
                                    <div class="fw-light mt-1">
                                        <a href="https://codeberg.org/distrochooser/distrochooser"
                                            class="me-2 link-underline link-underline-opacity-0">
                                            <Icon name="ion:ios-link" class="align-middle me-1" />
                                            <span class="align-middle">Codeberg</span>
                                        </a>
                                        <a href="https://github.com/distrochooser/distrochooser"
                                            class="me-2 link-underline link-underline-opacity-0">
                                            <Icon name="ion:ios-link" class="align-middle me-1" />
                                            <span class="align-middle">Github</span>
                                        </a>
                                        <a href="https://discord.gg/aDkCutfqak"
                                            class="me-2 link-underline link-underline-opacity-0">
                                            <Icon name="ion:ios-link" class="align-middle me-1" />
                                            <span class="align-middle">Discord</span>
                                        </a>
                                        <a href="https://fosstodon.org/@distrochooser"
                                            class="me-2 link-underline link-underline-opacity-0">
                                            <Icon name="ion:ios-link" class="align-middle me-1" />
                                            <span class="align-middle">Fediverse</span>
                                        </a>
                                    </div>
                                </div>
                            </div>
                            <div class="mb-3">
                                <label for="feedbacktext" class="form-label">
                                    <LanguageTranslation translation-key="feedback_description" />
                                </label>
                                <textarea class="form-control" rows="5" id="feedbacktext" v-model="givenFeedback"
                                    v-on:change="store.resetGivenFeedbackInStore()"
                                    v-on:keypress="store.resetGivenFeedbackInStore()"></textarea>
                            </div>

                            <div class="form-check mb-3">
                                <input type="checkbox" class="form-check-input" id="is_bug"
                                    v-model="isGivenFeedbackBug" />
                                <label class="form-check-label" for="is_bug">
                                    <LanguageTranslation translation-key="feedback_is_bug" />
                                </label>
                            </div>

                            <div class="form-check mb-3">
                                <input type="checkbox" class="form-check-input" id="can_be_shared"
                                    v-model="canBeShared" />
                                <label class="form-check-label" for="can_be_shared">
                                    <LanguageTranslation translation-key="can-be-shared" />
                                    <a :href="'/pages/feedback/' + store.session.languageCode" target="_blank"
                                        class="ms-1">
                                        <LanguageTranslation translation-key="can-be-shared-remark" />
                                    </a>
                                </label>
                            </div>
                            <button type="submit" class="btn btn-primary" v-on:click.prevent="updateFeedback"
                                :disabled="givenFeedbackThere">
                                <LanguageTranslation translation-key="SAVE_FEEDBACK" />
                            </button>
                            <span class="ms-2 badge  rounded-pill text-bg-success text-light" v-if="givenFeedbackThere">
                                <Icon name="ion:ios-save" class="align-bottom me-1"></Icon>
                                <LanguageTranslation translation-key="THANK_YOU_FOR_YOUR_FEEDBACK" />
                            </span>
                        </form>
                    </div>
                </div>
            </div>
        </div>
    </div>
</template>
<script setup lang="ts">
import { computed, ref } from 'vue';
import type { FeedbackWidget } from '../../sdk';
import { useSessionStore } from '../../states/session';

const store = useSessionStore();
const givenFeedback = ref(store.givenFeedback)
const isGivenFeedbackBug = ref(store.isGivenFeedbackBug)
const canBeShared = ref(store.canBeShared)
const givenFeedbackThere = computed(() => store.givenFeedback !== null && store.givenFeedback !== '')
interface WidgetProps {
    widget: FeedbackWidget;
}
const props = defineProps<WidgetProps>();
const updateFeedback = () => {
    store.givenFeedback = givenFeedback.value
    store.isGivenFeedbackBug = isGivenFeedbackBug.value
    store.canBeShared = canBeShared.value
    store.updateGivenFeedback()
}
</script>
