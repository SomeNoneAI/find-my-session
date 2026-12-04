<script setup lang="ts">
import { computed } from "vue";

import { t } from "@/i18n";
import type { SearchStatus, SessionSummaryDTO } from "@/types";
import { formatDate, harnessLabel, relativeDate, shortPath } from "@/utils";

import AgentIcon from "./AgentIcon.vue";
import Icon from "./Icon.vue";

const props = defineProps<{
  sessions: SessionSummaryDTO[];
  selectedRef: string | null;
  compact: boolean;
  status: SearchStatus;
}>();

const emit = defineEmits<{
  select: [ref: string];
  clearFilters: [];
}>();

const searching = computed(
  () => props.status === "searching" || props.status === "refreshing",
);

function sessionTitle(session: SessionSummaryDTO): string {
  return session.title || session.first_prompt || t("unnamedSession");
}

function sessionPreview(session: SessionSummaryDTO): string {
  return session.last_prompt || session.first_prompt || "";
}

function sessionAriaLabel(session: SessionSummaryDTO): string {
  return t("sessionAriaLabel", {
    title: sessionTitle(session),
    harness: harnessLabel(session.harness),
    time: relativeDate(session.updated),
  });
}

function hoursSince(value: string | null): number {
  if (!value) return Number.POSITIVE_INFINITY;
  return (Date.now() - new Date(value).getTime()) / 3600000;
}

const groups = computed(() => {
  const today: SessionSummaryDTO[] = [];
  const week: SessionSummaryDTO[] = [];
  const earlier: SessionSummaryDTO[] = [];
  for (const session of props.sessions) {
    const hours = hoursSince(session.updated);
    if (hours < 24) today.push(session);
    else if (hours < 24 * 7) week.push(session);
    else earlier.push(session);
  }
  return [
    { key: "today", label: t("today"), items: today },
    { key: "week", label: t("thisWeek"), items: week },
    { key: "earlier", label: t("earlier"), items: earlier },
  ].filter((group) => group.items.length > 0);
});
</script>

<template>
  <div class="session-scroll">
    <div v-if="searching" class="session-skeletons" aria-hidden="true">
      <div v-for="index in 5" :key="index" class="skeleton-card">
        <div class="skeleton-line"></div>
        <div class="skeleton-line"></div>
        <div class="skeleton-line"></div>
      </div>
    </div>

    <template v-else-if="sessions.length">
      <section v-for="group in groups" :key="group.key">
        <p class="group-label">{{ group.label }}</p>
        <button
          v-for="(session, index) in group.items"
          :key="session.ref"
          class="session-card"
          :class="{ 'is-selected': session.ref === selectedRef }"
          :style="{ '--i': index }"
          type="button"
          :aria-label="sessionAriaLabel(session)"
          @click="emit('select', session.ref)"
        >
          <span v-if="compact" class="session-card__line">
            <AgentIcon :harness="session.harness" size="md" />
            <span class="session-card__title">{{ sessionTitle(session) }}</span>
            <time
              class="session-card__time"
              :datetime="session.updated || ''"
              :title="formatDate(session.updated)"
            >{{ relativeDate(session.updated) }}</time>
          </span>
          <template v-else>
            <span class="session-card__top">
              <AgentIcon :harness="session.harness" size="md" />
              <span class="session-card__agent">{{ harnessLabel(session.harness) }}</span>
              <span v-if="session.archived" class="archived-pill">{{
                t("archivedBadge")
              }}</span>
              <time
                class="session-card__time"
                :datetime="session.updated || ''"
                :title="formatDate(session.updated)"
              >{{ relativeDate(session.updated) }}</time>
            </span>
            <span class="session-card__title">{{ sessionTitle(session) }}</span>
            <span v-if="sessionPreview(session)" class="session-card__preview">{{
              sessionPreview(session)
            }}</span>
            <span class="session-card__footer">
              <Icon name="folder" size="sm" />
              <span :title="session.cwd || ''">{{ shortPath(session.cwd) }}</span>
            </span>
          </template>
        </button>
      </section>
    </template>

    <div v-else class="empty-list">
      <div class="empty-icon">
        <Icon name="search" size="lg" />
      </div>
      <h3>{{ t("noResults") }}</h3>
      <p>{{ t("noResultsHint") }}</p>
      <button class="text-link" type="button" @click="emit('clearFilters')">
        {{ t("clearFilters") }}
      </button>
    </div>
  </div>
</template>
