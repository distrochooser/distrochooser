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
    <div class="card glossary-card">
        <div class="card-body">
            <h5 class="card-title mb-3">
                {{ sessionStore.__i("glossary-title") }}: {{ glossaryEntry.content }}
            </h5>
            <div class="card-text">
                <p>
                    {{ sessionStore.__i(glossaryEntry.replacement) }}
                </p>
                <a v-for="(value, key) in sessionStore.session.glossary.find(l => l.key).links.split(',')" :key="key"
                    :href='getExternalLink(sessionStore.session.baseUrl, sessionStore.session.resultId, sessionStore.session.languageCode, "", value, true)'>
                    {{ value }}
                </a>

                <div class="mt-3">
                    <button v-on:click="onClose(glossaryEntry.content)" type="button" class="btn btn-danger btn-sm">

                        <Icon name="ion:close-circled" class="align-middle" />
                        {{
                            sessionStore.__i("hide") }}
                    </button>
                </div>
            </div>
        </div>
    </div>
</template>
<script lang="ts" setup>
import { useSessionStore } from '../states/session';
import { getExternalLink } from '../util/links';
import type { TextPart } from '../util/texts';


interface GlossaryProps {
    glossaryEntry: TextPart;
    onClose: (ke: string) => void;
}

const sessionStore = useSessionStore();
const props = defineProps<GlossaryProps>();
</script>