<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch, watchEffect } from "vue";

import { getLocale, locales, setLocale, t } from "@/i18n";
import { useTheme } from "@/composables/useTheme";
import { useToast } from "@/composables/useToast";
import { useWorkspace } from "@/composables/useWorkspace";
import { readStoredFlag, writeStoredFlag } from "@/utils";

import FilterBar from "@/components/FilterBar.vue";
import Icon from "@/components/Icon.vue";
import SessionDetail from "@/components/SessionDetail.vue";
import SessionList from "@/components/SessionList.vue";
import Sidebar from "@/components/Sidebar.vue";
import StatsPanel from "@/components/StatsPanel.vue";
import Toast from "@/components/Toast.vue";

const store = useWorkspace();
const { themeToggleLabel, toggleTheme } = useTheme();
const { showToast } = useToast();

const compact = ref(readStoredFlag("fms-ui-compact"));
const statsVisible = ref(false);
const statsPanelEl = ref<HTMLElement | null>(null);
const language = ref(getLocale());
const sidebarOpen = ref(false);
const showDetail = ref(false);
const searchInput = ref<HTMLInputElement | null>(null);
const filterBar = ref<InstanceType<typeof FilterBar> | null>(null);
const searchText = ref(store.filters.query);

watchEffect(() => {
  document.title = t("localPanelTitle");
});

watch(compact, (value) => {
  writeStoredFlag("fms-ui-compact", value);
  document.body.classList.toggle("compact", value);
});

watch(language, (value) => {
  setLocale(value);
});

watch(statsVisible, async (visible) => {
  if (!visible) return;
  await nextTick();
  statsPanelEl.value?.querySelector("button")?.focus();
});

let searchTimer: ReturnType<typeof setTimeout> | undefined;

function runSearch(): void {
  clearTimeout(searchTimer);
  const query = searchText.value.trim();
  if (query !== store.filters.query.trim()) {
    store.filters.query = query;
    void store.searchSessions();
  }
}

function queueSearch(): void {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(runSearch, 300);
}

function onSearchEnter(): void {
  runSearch();
  const first = store.visibleSessions[0];
  if (first) selectSession(first.ref);
}

function applyFilters(): void {
  // "Archived" quick nav forces the include-archived flag on; turning the
  // switch back off returns to the neutral "all" quick nav.
  if (store.quick === "archived" && !store.filters.archived) store.setQuick("all");
  void store.searchSessions();
}

function selectSession(ref: string): void {
  void store.loadSession(ref);
  if (window.matchMedia("(max-width: 760px)").matches) showDetail.value = true;
}

function onQuickChanged(value: "all" | "recent" | "archived"): void {
  store.setQuick(value);
  void store.searchSessions();
}

function onAgentChanged(value: string): void {
  store.filters.harness = value;
  store.setQuick("all");
  void store.searchSessions();
}

function clearFilters(): void {
  store.filters.query = "";
  store.filters.harness = "";
  store.filters.cwd = "";
  store.filters.since = "";
  store.filters.archived = false;
  store.filters.deep = false;
  store.setQuick("all");
  searchText.value = "";
  void store.searchSessions();
}

async function rescan(): Promise<void> {
  await store.searchSessions({ refresh: true });
  if (store.searchStatus !== "error") showToast(t("rescanDone"));
}

function trapSheetFocus(event: KeyboardEvent): void {
  const root = statsPanelEl.value;
  if (!root) return;
  const focusables = [
    ...root.querySelectorAll<HTMLElement>(
      "button, [href], input, select, [tabindex]:not([tabindex='-1'])",
    ),
  ].filter((el) => !el.hasAttribute("disabled"));
  if (!focusables.length) return;
  const first = focusables[0];
  const last = focusables[focusables.length - 1];
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}

function onKeydown(event: KeyboardEvent): void {
  const meta = event.metaKey || event.ctrlKey;
  if (meta && event.key.toLowerCase() === "k") {
    event.preventDefault();
    searchInput.value?.focus();
    searchInput.value?.select();
    return;
  }
  if (event.key === "Escape") {
    if (statsVisible.value) {
      statsVisible.value = false;
      return;
    }
    if (filterBar.value?.isPopoverOpen()) {
      filterBar.value.closePopover();
      return;
    }
    if (document.activeElement === searchInput.value) {
      searchInput.value?.blur();
      return;
    }
    sidebarOpen.value = false;
    return;
  }
  if (statsVisible.value && event.key === "Tab") {
    trapSheetFocus(event);
    return;
  }
  if (document.activeElement !== searchInput.value) return;
  if (event.key === "ArrowDown" || event.key === "ArrowUp") {
    const list = store.visibleSessions;
    if (!list.length) return;
    event.preventDefault();
    const index = list.findIndex((session) => session.ref === store.selectedRef);
    const next = (index + (event.key === "ArrowDown" ? 1 : -1) + list.length) % list.length;
    selectSession(list[next].ref);
  } else if (event.key === "Enter") {
    const first = store.visibleSessions[0];
    if (!first) return;
    event.preventDefault();
    runSearch();
    selectSession(first.ref);
  }
}

onMounted(() => {
  document.body.classList.toggle("compact", compact.value);
  document.addEventListener("keydown", onKeydown);
  void Promise.all([store.loadHarnesses(), store.searchSessions()]);
});

onBeforeUnmount(() => {
  document.removeEventListener("keydown", onKeydown);
});
</script>

<template>
  <div class="ambient" aria-hidden="true"></div>
  <div class="desktop">
    <div class="window">
      <div class="window-frame" :class="{ 'is-sidebar-open': sidebarOpen }">
        <header class="titlebar">
          <div class="titlebar-left">
            <div class="traffic" aria-hidden="true"><span></span><span></span><span></span></div>
            <a class="brand" href="/" :aria-label="t('brandHome')">
              <span class="brand-mark"><Icon name="sparkles" /></span>
              <span class="brand-name">Find My Session</span>
            </a>
          </div>

          <div class="global-search">
            <Icon name="search" />
            <label class="visually-hidden" for="global-search">{{ t("searchAria") }}</label>
            <input
              id="global-search"
              ref="searchInput"
              v-model="searchText"
              type="search"
              autocomplete="off"
              spellcheck="false"
              :placeholder="t('searchPlaceholder')"
              @input="queueSearch"
              @keydown.enter.prevent="onSearchEnter"
            >
            <kbd class="kbd">⌘K</kbd>
          </div>

          <div class="toolbar-actions">
            <button
              class="tool-button sidebar-toggle"
              type="button"
              :aria-label="t('sidebarToggle')"
              :title="t('sidebarToggle')"
              @click="sidebarOpen = !sidebarOpen"
            >
              <Icon name="sidebar" />
            </button>
            <button
              class="tool-button hide-mobile"
              type="button"
              :aria-label="t('rescan')"
              :title="t('rescan')"
              @click="rescan"
            >
              <Icon name="refresh" :class="{ 'is-spinning': store.refreshLoading }" />
            </button>
            <button
              class="tool-button"
              type="button"
              :aria-label="themeToggleLabel"
              :title="themeToggleLabel"
              @click="toggleTheme"
            >
              <Icon name="sun" class="theme-sun" />
              <Icon name="moon" class="theme-moon" />
            </button>
            <button
              class="tool-button hide-mobile"
              type="button"
              :aria-label="t('statsTitle')"
              :title="t('statsTitle')"
              @click="statsVisible = true"
            >
              <Icon name="chart" />
            </button>
            <label class="lang-wrap">
              <span class="visually-hidden">{{ t("language") }}</span>
              <select
                id="language-select"
                v-model="language"
                class="lang-select"
                :aria-label="t('language')"
              >
                <option v-for="item in locales" :key="item.code" :value="item.code">
                  {{ item.label }}
                </option>
              </select>
              <Icon name="chevron-down" size="sm" />
            </label>
          </div>
        </header>

        <div class="window-body" :class="{ 'show-detail': showDetail }">
          <Sidebar
            :quick="store.quick"
            :active-harness="store.filters.harness"
            :harness-options="store.harnessOptions"
            :compact="compact"
            @quick-changed="onQuickChanged"
            @agent-changed="onAgentChanged"
            @compact-changed="(value) => (compact = value)"
          />

          <section class="list-pane" :aria-label="t('sessionResults')">
            <div class="list-head">
              <p class="side-label">{{ t("sessionsTitle") }}</p>
              <span id="results-status" class="list-status" role="status">{{
                store.resultsLabel
              }}</span>
            </div>
            <FilterBar
              ref="filterBar"
              :filters="store.filters"
              :harness-options="store.harnessOptions"
              :refresh-loading="store.refreshLoading"
              @apply="applyFilters"
              @rescan="rescan"
            />
            <SessionList
              :sessions="store.visibleSessions"
              :selected-ref="store.selectedRef"
              :compact="compact"
              :status="store.searchStatus"
              @select="selectSession"
              @clear-filters="clearFilters"
            />
          </section>

          <SessionDetail
            :view="store.detailView"
            :detail="store.detail"
            :detail-error="store.detailError"
            :tab="store.tab"
            :prompts="store.prompts"
            :prompt-loading="store.promptLoading"
            :prompt-error="store.promptError"
            :prompt-order="store.promptOrder"
            @select-tab="store.selectTab"
            @update:prompt-order="store.setPromptOrder"
            @page-prompts="store.pagePrompts"
            @back="showDetail = false"
          />
        </div>
      </div>
    </div>
  </div>

  <div v-if="statsVisible" ref="statsPanelEl">
    <StatsPanel @close="statsVisible = false" />
  </div>
  <Toast />
</template>
