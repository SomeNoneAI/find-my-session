<script setup lang="ts">
import { t } from "@/i18n";
import type { HarnessRow } from "@/types";
import { harnessLabel } from "@/utils";

import AgentIcon from "./AgentIcon.vue";
import Icon from "./Icon.vue";

export type QuickFilter = "all" | "recent" | "archived";

defineProps<{
  quick: QuickFilter;
  activeHarness: string;
  harnessOptions: HarnessRow[];
  compact: boolean;
}>();

const emit = defineEmits<{
  quickChanged: [value: QuickFilter];
  agentChanged: [value: string];
  compactChanged: [value: boolean];
}>();
</script>

<template>
  <aside class="sidebar" :aria-label="t('library')">
    <div>
      <p class="side-label">{{ t("library") }}</p>
      <nav class="side-group" :aria-label="t('library')">
        <button
          class="side-item"
          :class="{ 'is-active': quick === 'all' }"
          type="button"
          @click="emit('quickChanged', 'all')"
        >
          <Icon name="layers" />
          <span class="side-item__label">{{ t("allSessions") }}</span>
        </button>
        <button
          class="side-item"
          :class="{ 'is-active': quick === 'recent' }"
          type="button"
          @click="emit('quickChanged', 'recent')"
        >
          <Icon name="clock" />
          <span class="side-item__label">{{ t("recent7") }}</span>
        </button>
        <button
          class="side-item"
          :class="{ 'is-active': quick === 'archived' }"
          type="button"
          @click="emit('quickChanged', 'archived')"
        >
          <Icon name="archive" />
          <span class="side-item__label">{{ t("archivedOnly") }}</span>
        </button>
      </nav>
    </div>
    <div>
      <p class="side-label">{{ t("agents") }}</p>
      <nav class="side-group" :aria-label="t('agents')">
        <button
          class="side-item"
          :class="{ 'is-active': activeHarness === '' }"
          type="button"
          @click="emit('agentChanged', '')"
        >
          <Icon name="layers" />
          <span class="side-item__label">{{ t("allAgents") }}</span>
        </button>
        <button
          v-for="row in harnessOptions"
          :key="row.name"
          class="side-item"
          :class="{ 'is-active': activeHarness === row.name }"
          type="button"
          :title="`${row.variants} · ${row.store}`"
          @click="emit('agentChanged', row.name)"
        >
          <AgentIcon :harness="row.name" />
          <span class="side-item__label">{{ harnessLabel(row.name) }}</span>
        </button>
      </nav>
    </div>
    <div class="sidebar-footer">
      <button
        class="toggle-row"
        type="button"
        role="switch"
        :aria-checked="compact ? 'true' : 'false'"
        @click="emit('compactChanged', !compact)"
      >
        <span>{{ t("compactMode") }}</span>
        <span class="switch" aria-hidden="true"></span>
      </button>
    </div>
  </aside>
</template>
