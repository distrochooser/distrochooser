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
        <h1>
            <LanguageTranslation translation-key="glossary-page-title" />
        </h1>
        <table class="table table-striped mt-3">
            <tbody>
                <tr v-for="(value, key) in sessionStore.session.glossary" :key="key">
                    <th class="text-uppercase">
                        <span class="text-start align-middle">
                            {{ sessionStore.__i(value.key) }}
                        </span>
                    </th>
                    <td>
                        <div>
                            {{ sessionStore.__i(value.definition) }}
                        </div>
                        <a v-for="(source, source_key) in value.links.split(',')" :key="source_key"
                            :href="getLink(source)">{{ source }}
                        </a>
                    </td>
                </tr>
            </tbody>
        </table>
    </div>
</template>
<script setup lang="ts">
import { EntryPointEnum } from '../../../sdk';
import { useSessionStore } from '../../../states/session';
import { getExternalLink } from '../../../util/links';

declare module 'nuxt/app' {
    interface NuxtLayouts {
        'custom': unknown
    }
}
// ---cut---
definePageMeta({
    layout: 'page',
    entryPoint: EntryPointEnum.Glossary
})

const sessionStore = useSessionStore()



const getLink = (source: string) => {
    return getExternalLink(sessionStore.session.baseUrl, sessionStore.session.resultId, sessionStore.session.languageCode, "", source, true).toString()
}
</script>