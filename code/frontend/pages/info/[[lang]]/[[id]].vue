<template>
    <div v-if="choosable">
        <h1>
            {{ choosable.name }}
        </h1>
        <LanguageTranslation :translation-key="choosable.catalogueId + '-description'" />

        <ul class="list-group mt-3">
            <li class="list-group-item d-flex justify-content-between align-items-center"
                v-for="(value, key) in choosable.meta" :key="key">
                <LanguageTranslation :translation-key="key" />
                <ChoosableMeta :choosable="choosable" :metaKey="key" :metaValue="value" />

            </li>
        </ul>
    </div>
</template>
<script setup lang="ts">
import { computed, onMounted } from 'vue';
import { useSessionStore } from '../../../states/session';
import { useRoute } from 'vue-router';
import LanguageTranslation from '../../../components/LanguageTranslation.vue';
import ChoosableMeta from '../../../components/widgets/rankedchoosable/ChoosableMeta.vue';

declare module 'nuxt/app' {
    interface NuxtLayouts {
        'custom': unknown
    }
}
// ---cut---
definePageMeta({
    layout: 'page',
})
const sessionStore = useSessionStore()
const router = useRoute();
const lang: string = router.params.lang as string;
const id: string = router.params.id as string;

onMounted(() => {
    sessionStore.getChoosables()
})

const choosable = computed(() => sessionStore.choosables.find(c => c.catalogueId == id))

</script>