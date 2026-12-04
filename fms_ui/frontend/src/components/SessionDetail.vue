<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";

import { t } from "@/i18n";
import type {
  DetailTab,
  DetailView,
  PromptListingDTO,
  SessionDetailDTO,
  TodoDTO,
  ToolCallDTO,
} from "@/types";
import { copyText, formatDate, harnessLabel, relativeDate, shortPath } from "@/utils";
import { useToast } from "@/composables/useToast";

import AgentIcon from "./AgentIcon.vue";
import Icon from "./Icon.vue";
import PromptListing from "./PromptListing.vue";
import ProseBlock from "./ProseBlock.vue";

const props = defineProps<{
  view: DetailView;
  detail: SessionDetailDTO | null;
  detailError: string;
  tab: DetailTab;
  prompts: PromptListingDTO | null;
  promptLoading: boolean;
  promptError: string;
  promptOrder: "oldest" | "newest";
}>();

const emit = defineEmits<{
  selectTab: [tab: DetailTab];
  "update:promptOrder": [order: "oldest" | "newest"];
  pagePrompts: [direction: 1 | -1];
  back: [];
}>();

const { showToast } = useToast();
const pane = ref<HTMLElement | null>(null);

const tabs: Array<{ id: DetailTab; label: string }> = [
  { id: "overview", label: "overview" },
  { id: "prompts", label: "userPrompts" },
  { id: "recent", label: "recentTurns" },
];

const tabIndex = computed(() => Math.max(0, tabs.findIndex((item) => item.id === props.tab)));

const detailTitle = computed(() => {
  if (props.detailError) return t("sessionReadFailed");
  const detail = props.detail;
  if (!detail) return "";
  return detail.title || detail.first_prompt || t("unnamedSession");
});

const openStatuses = new Set(["pending", "in_progress", "processing", "blocked"]);

const sortedTodos = computed<TodoDTO[]>(() => {
  const todos = props.detail?.todos || [];
  return [...todos].sort((a, b) => {
    const aOpen = openStatuses.has(a.status || "") ? 0 : 1;
    const bOpen = openStatuses.has(b.status || "") ? 0 : 1;
    return aOpen - bOpen;
  });
});

function todoDone(todo: TodoDTO): boolean {
  return !openStatuses.has(todo.status || "");
}

function exchangeTools(tools: ToolCallDTO[]): string {
  if (!tools.length) return "";
  const counts = new Map<string, number>();
  for (const tool of tools) counts.set(tool.name, (counts.get(tool.name) || 0) + 1);
  return [...counts.entries()].map(([name, count]) => `${name} ×${count}`).join(" · ");
}

function onTabKeydown(event: KeyboardEvent): void {
  const currentIndex = tabs.findIndex((item) => item.id === props.tab);
  let nextIndex: number | null = null;
  if (event.key === "ArrowRight") nextIndex = (currentIndex + 1) % tabs.length;
  if (event.key === "ArrowLeft") nextIndex = (currentIndex - 1 + tabs.length) % tabs.length;
  if (event.key === "Home") nextIndex = 0;
  if (event.key === "End") nextIndex = tabs.length - 1;
  if (nextIndex !== null) {
    event.preventDefault();
    const next = tabs[nextIndex].id;
    emit("selectTab", next);
    document.getElementById(`tab-${next}`)?.focus();
  }
}

async function copyRef(): Promise<void> {
  if (!props.detail) return;
  try {
    await copyText(props.detail.ref);
    showToast(t("copiedRef"));
  } catch (error) {
    showToast(t("copyFailed"), { sticky: true });
  }
}

async function copyPath(): Promise<void> {
  if (!props.detail) return;
  try {
    await copyText(props.detail.path);
    showToast(t("copiedPath"));
  } catch (error) {
    showToast(t("copyFailed"), { sticky: true });
  }
}

async function copyResumeCommand(): Promise<void> {
  const argv = props.detail?.resume_argv;
  if (!argv) return;
  try {
    await copyText(argv.join(" "));
    showToast(t("copiedResumeCommand"));
  } catch (error) {
    showToast(t("copyFailed"), { sticky: true });
  }
}

watch(
  () => props.view,
  (view) => {
    if (view === "content") {
      void nextTick(() => pane.value?.scrollTo({ top: 0 }));
    }
  },
);
</script>

<template>
  <section ref="pane" class="detail-pane" :aria-label="t('sessionDetail')">
    <div v-if="view === 'empty'" class="detail-empty">
      <div class="empty-orbit">
        <Icon name="sparkles" size="lg" />
      </div>
      <p class="eyebrow">{{ t("restoreContext") }}</p>
      <h2>{{ t("emptyHeadline") }}<br ><em>{{ t("emptyHeadlineAccent") }}</em></h2>
      <p>{{ t("emptyDescription") }}</p>
      <div class="empty-hint">
        <Icon name="chevron-left" size="sm" />
        <span>{{ t("selectSessionHint") }}</span>
      </div>
    </div>

    <div v-else-if="view === 'loading'" class="detail-loading">
      <span class="loading-rule"></span>
      <p>{{ t("loadingDetail") }}</p>
    </div>

    <div v-else class="detail-inner">
      <button class="back-button" type="button" @click="emit('back')">
        <Icon name="chevron-left" size="sm" />
        {{ t("back") }}
      </button>

      <div class="detail-hero">
        <div class="detail-hero__top">
          <AgentIcon :harness="detail?.harness || ''" size="lg" />
          <div class="detail-hero__meta">
            <span class="detail-hero__agent">
              {{ detailError ? "ERROR" : detail ? harnessLabel(detail.harness) : ""
              }}<template v-if="!detailError && detail?.archived">
                · {{ t("archivedBadge") }}</template>
            </span>
            <span class="detail-hero__ref">{{ detail?.ref }}</span>
          </div>
        </div>
        <h1 class="detail-title">{{ detailTitle }}</h1>
        <div class="detail-actions">
          <button
            v-if="detail?.resume_argv"
            class="pill pill--primary"
            type="button"
            :title="(detail.resume_argv || []).join(' ')"
            @click="copyResumeCommand"
          >
            <span>{{ t("resumeCommand") }}</span>
            <span class="pill__circle"><Icon name="arrow-right" /></span>
          </button>
          <button class="pill" type="button" @click="copyRef">
            <Icon name="copy" />
            <span>{{ t("copyRef") }}</span>
          </button>
          <button class="pill" type="button" @click="copyPath">
            <Icon name="folder" />
            <span>{{ t("copyPath") }}</span>
          </button>
        </div>
      </div>

      <dl class="meta-card">
        <div class="meta-cell">
          <dt>{{ t("factUpdated") }}</dt>
          <dd :title="detail ? formatDate(detail.updated) : ''">
            {{ detail ? formatDate(detail.updated) : "" }}
          </dd>
        </div>
        <div class="meta-cell">
          <dt>{{ t("factProject") }}</dt>
          <dd :title="detail?.cwd || ''">{{ shortPath(detail?.cwd) }}</dd>
        </div>
        <div class="meta-cell">
          <dt>{{ t("factBranch") }}</dt>
          <dd :title="detail?.branch || ''">{{ detail?.branch || t("notRecorded") }}</dd>
        </div>
        <div class="meta-cell">
          <dt>{{ t("factModel") }}</dt>
          <dd :title="detail?.model || ''">{{ detail?.model || t("notRecorded") }}</dd>
        </div>
      </dl>

      <div class="segmented" role="tablist" :aria-label="t('detailTabs')" @keydown="onTabKeydown">
        <span
          class="segmented__indicator"
          :style="{ transform: `translateX(${tabIndex * 100}%)` }"
          aria-hidden="true"
        ></span>
        <button
          v-for="item in tabs"
          :id="`tab-${item.id}`"
          :key="item.id"
          class="segment-btn"
          type="button"
          role="tab"
          :aria-selected="tab === item.id ? 'true' : 'false'"
          aria-controls="detail-panel"
          :tabindex="tab === item.id ? 0 : -1"
          @click="emit('selectTab', item.id)"
        >
          {{ t(item.label) }}
        </button>
      </div>

      <div
        id="detail-panel"
        class="tab-panel"
        role="tabpanel"
        tabindex="0"
        :aria-labelledby="`tab-${tab}`"
      >
        <div v-if="detailError" class="inline-error">{{ detailError }}</div>

        <template v-else-if="detail">
          <div v-if="tab === 'overview'">
            <p v-if="
              !detail.first_prompt &&
              !(detail.last_prompt && detail.last_prompt !== detail.first_prompt) &&
              !detail.compact_summary &&
              !detail.todos.length &&
              !detail.edited_files.length &&
              !detail.recent_tools.length
            " class="prose prose--muted">
              {{ t("noOverview") }}
            </p>
            <section v-if="detail.first_prompt" class="section-card">
              <div class="section-head">
                <h2 class="section-title">{{ t("task") }}</h2>
                <Icon name="sparkles" size="sm" />
              </div>
              <ProseBlock :text="detail.first_prompt" />
            </section>
            <section
              v-if="detail.last_prompt && detail.last_prompt !== detail.first_prompt"
              class="section-card"
            >
              <div class="section-head">
                <h2 class="section-title">{{ t("latestRequest") }}</h2>
                <span class="section-tag">{{ relativeDate(detail.updated) }}</span>
              </div>
              <ProseBlock :text="detail.last_prompt" style-class="prose--muted" />
            </section>
            <section v-if="detail.compact_summary" class="section-card">
              <div class="section-head">
                <h2 class="section-title">{{ t("compactSummary") }}</h2>
                <span class="section-tag">{{ formatDate(detail.updated) }}</span>
              </div>
              <ProseBlock :text="detail.compact_summary" />
            </section>
            <div v-if="detail.todos.length || detail.edited_files.length" class="overview-grid">
              <section v-if="detail.todos.length" class="section-card">
                <div class="section-head">
                  <h2 class="section-title">{{ t("todos") }}</h2>
                  <span class="section-tag">{{ detail.todos.length }}</span>
                </div>
                <div class="list-rows">
                  <div v-for="(todo, index) in sortedTodos" :key="index" class="list-row">
                    <span class="todo-dot" :class="{ 'todo-dot--done': todoDone(todo) }"></span>
                    <span class="list-row__label">{{
                      todo.subject || todo.content || t("unnamedTodo")
                    }}</span>
                    <span class="todo-status">{{
                      todoDone(todo) ? t("completed") : t("pending")
                    }}</span>
                  </div>
                </div>
              </section>
              <section v-if="detail.edited_files.length" class="section-card">
                <div class="section-head">
                  <h2 class="section-title">{{ t("editedFiles") }}</h2>
                  <span class="section-tag">{{ detail.edited_files.length }}</span>
                </div>
                <div class="list-rows">
                  <div v-for="(file, index) in detail.edited_files" :key="index" class="list-row">
                    <span class="list-row__label mono-path" :title="file.path || ''">{{
                      shortPath(file.path)
                    }}</span>
                    <span class="list-row__count">×{{ file.count || 1 }}</span>
                  </div>
                </div>
              </section>
            </div>
            <section v-if="detail.recent_tools.length" class="section-card">
              <div class="section-head">
                <h2 class="section-title">{{ t("recentTools") }}</h2>
                <Icon name="terminal" size="sm" />
              </div>
              <div class="tool-chips">
                <span
                  v-for="(tool, index) in [...detail.recent_tools].reverse()"
                  :key="index"
                  class="tool-chip"
                  :title="tool.detail"
                >{{ tool.name }}</span>
              </div>
            </section>
          </div>

          <PromptListing
            v-else-if="tab === 'prompts'"
            :listing="prompts"
            :loading="promptLoading"
            :error="promptError"
            :order="promptOrder"
            @update:order="emit('update:promptOrder', $event)"
            @page="emit('pagePrompts', $event)"
          />

          <div v-else>
            <p v-if="!detail.exchanges.length" class="prose prose--muted">
              {{ t("noRecentTurns") }}
            </p>
            <template v-for="(exchange, index) in detail.exchanges" :key="index">
              <article v-if="exchange.user" class="turn turn--user">
                <h2 class="turn-label">
                  {{ t("roleUser") }} · {{ formatDate(exchange.timestamp) }}
                </h2>
                <div class="bubble bubble--user">
                  <p class="bubble-text">{{ exchange.user }}</p>
                </div>
              </article>
              <article v-if="exchange.assistant.length" class="turn">
                <h2 class="turn-label">{{ t("roleAssistant") }}</h2>
                <div
                  v-for="(text, assistantIndex) in exchange.assistant"
                  :key="assistantIndex"
                  class="bubble bubble--assistant"
                >
                  <p class="bubble-text">{{ text }}</p>
                </div>
                <div v-if="exchangeTools(exchange.tools)" class="turn-tools">
                  {{ t("toolsUsed") }}: {{ exchangeTools(exchange.tools) }}
                </div>
              </article>
            </template>
          </div>
        </template>
      </div>
    </div>
  </section>
</template>
