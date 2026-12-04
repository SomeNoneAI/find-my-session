<script setup lang="ts">
import { onMounted, ref } from "vue";

import { fetchStats } from "@/api";
import { t } from "@/i18n";
import type { StatsRowDTO } from "@/types";
import { harnessLabel } from "@/utils";

import Icon from "./Icon.vue";

const emit = defineEmits<{ close: [] }>();

const rows = ref<StatsRowDTO[] | null>(null);
const loading = ref(true);
const error = ref("");

function formatNumber(value: number | null): string {
  return value === null ? "-" : value.toLocaleString();
}

function formatCost(value: number | null): string {
  return value === null ? "-" : value.toFixed(4);
}

function usageCell(row: StatsRowDTO, key: "tokens_input" | "tokens_output" | "cost_usd"): string {
  if (row.sessions_with_usage === 0) return "-";
  if (key === "cost_usd") return formatCost(row[key]);
  return formatNumber(row[key]);
}

onMounted(async () => {
  try {
    const response = await fetchStats();
    rows.value = response.stats;
  } catch (cause) {
    error.value = t("statsLoadFailed", { message: String(cause) });
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <div class="overlay">
    <div class="overlay-backdrop" @click="emit('close')"></div>
    <section class="sheet" role="dialog" aria-modal="true" :aria-label="t('statsTitle')">
      <div class="sheet-head">
        <h2>{{ t("statsTitle") }}</h2>
        <button
          class="sheet-close"
          type="button"
          :aria-label="t('statsClose')"
          @click="emit('close')"
        >
          <Icon name="x" />
        </button>
      </div>
      <p v-if="loading" class="prose prose--muted">{{ t("statsLoading") }}</p>
      <p v-else-if="error" class="prose prose--muted">{{ error }}</p>
      <p v-else-if="!rows || rows.length === 0" class="prose prose--muted">
        {{ t("statsEmpty") }}
      </p>
      <template v-else>
        <table class="stats-table">
          <thead>
            <tr>
              <th scope="col">{{ t("agents") }}</th>
              <th scope="col">{{ t("statsSessions") }}</th>
              <th scope="col">{{ t("statsUsageSessions") }}</th>
              <th scope="col">{{ t("statsInputTokens") }}</th>
              <th scope="col">{{ t("statsOutputTokens") }}</th>
              <th scope="col">{{ t("statsCost") }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.harness">
              <td>{{ harnessLabel(row.harness) }}</td>
              <td>{{ row.sessions }}</td>
              <td>{{ row.sessions_with_usage }}</td>
              <td>{{ usageCell(row, "tokens_input") }}</td>
              <td>{{ usageCell(row, "tokens_output") }}</td>
              <td>{{ usageCell(row, "cost_usd") }}</td>
            </tr>
          </tbody>
        </table>
        <p v-if="rows.some((row) => row.sessions_with_usage === 0)" class="stats-footnote">
          {{ t("statsNotRecorded") }}
        </p>
      </template>
    </section>
  </div>
</template>
