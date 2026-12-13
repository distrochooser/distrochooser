<template>
    <ClientOnly>
        <div class="main container">
            <div class="card text-center mt-3 border-danger">
                <div class="card-header">
                    <span class="badge text-bg-danger align-middle me-1">
                        {{ store.hardSessionFail.response.status }}
                    </span>
                    <span class="align-middle">
                        <b>
                            We decided to limit your access to this site.
                        </b>
                    </span>
                </div>
                <div class="card-body text-bg-danger">
                    <pre class="mt-2">{{ text }}</pre>
                </div>
                <div class="card-footer">{{ botsEmail }}</div>
            </div>
        </div>
    </ClientOnly>
</template>
<script setup lang="ts">
import { ref, onMounted, computed } from 'vue';
import { useSessionStore } from '../states/session';
const text = ref("")
onMounted(() => {
    store.hardSessionFail.response.text().then((value) => text.value = value)
})
const store = useSessionStore()
const botsEmail = computed(() => useRuntimeConfig().public.botsEmail)
</script>