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
    <div id="ad-slot-1" class="ad-container test-container">
        <!-- See ADR-0034 -->
    </div>
</template>
<script lang="ts" setup>
import { onMounted } from 'vue';
import { useSessionStore } from '../states/session';
const sessionStore = useSessionStore();
onMounted(() => {
    setTimeout(() => {
        sessionStore.containerVisible = document.querySelector("#ad-slot-1").getBoundingClientRect().height > 0
        sessionStore.updateSession(sessionStore.session.version, false)
    }, 1000)
})
</script>