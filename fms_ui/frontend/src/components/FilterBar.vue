<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from "vue";

import { fetchProjects } from "@/api";
import { t } from "@/i18n";
import type { HarnessRow, SearchFilters } from "@/types";
import { isAbortError, harnessLabel, shortPath } from "@/utils";

import Icon from "./Icon.vue";

const props = defineProps<{
  filters: SearchFilters;
  harnessOptions: HarnessRow[];
  refreshLoading: boolean;
}>();

const emit = defineEmits<{
  apply: [];
  rescan: [];
}>();

type PopoverKind = "agent" | "since" | "project" | "options";

const openKind = ref<PopoverKind | null>(null);
const popoverStyle = ref({ left: "0px", top: "0px" });
const popoverEl = ref<HTMLElement | null>(null);
const anchorEls: Partial<Record<PopoverKind, HTMLElement | null>> = {};

const sinceOptions: string[] = ["", "24h", "7d", "2w"];

function sinceLabel(value: string): string {
  if (value === "24h") return t("last24Hours");
  if (value === "7d") return t("last7Days");
  if (value === "2w") return t("last2Weeks");
  return t("anyTime");
}

const agentChipLabel = computed(() => props.filters.harness || t("allAgents"));
const sinceChipLabel = computed(() => sinceLabel(props.filters.since));
const projectChipLabel = computed(() =>
  props.filters.cwd ? shortPath(props.filters.cwd) : t("projectDirectory"),
);
const optionsActive = computed(() => props.filters.archived || props.filters.deep);

function registerAnchor(kind: PopoverKind) {
  return (el: unknown): void => {
    anchorEls[kind] = el instanceof HTMLElement ? el : null;
  };
}

function positionPopover(): void {
  const anchor = openKind.value ? anchorEls[openKind.value] : null;
  const popover = popoverEl.value;
  if (!anchor || !popover) return;
  const rect = anchor.getBoundingClientRect();
  const width = popover.offsetWidth;
  const height = popover.offsetHeight;
  const left = Math.max(12, Math.min(rect.left, window.innerWidth - width - 12));
  const top = Math.min(rect.bottom + 8, window.innerHeight - height - 12);
  popoverStyle.value = { left: `${left}px`, top: `${Math.max(12, top)}px` };
}

function openPopover(kind: PopoverKind): void {
  openKind.value = kind;
  if (kind === "project") void loadProjects();
  void nextTick(() => {
    positionPopover();
    if (kind === "project") {
      popoverEl.value?.querySelector("input")?.focus();
    }
  });
}

function togglePopover(kind: PopoverKind): void {
  if (openKind.value === kind) {
    openKind.value = null;
  } else {
    openPopover(kind);
  }
}

function closePopover(): void {
  openKind.value = null;
}

function isPopoverOpen(): boolean {
  return openKind.value !== null;
}

function chooseAgent(value: string): void {
  props.filters.harness = value;
  closePopover();
  emit("apply");
}

function chooseSince(value: string): void {
  props.filters.since = value;
  closePopover();
  emit("apply");
}

function chooseProject(value: string): void {
  props.filters.cwd = value;
  closePopover();
  emit("apply");
}

function clearProject(): void {
  props.filters.cwd = "";
  closePopover();
  emit("apply");
}

function applyFromInput(event: KeyboardEvent): void {
  if (event.key !== "Enter") return;
  event.preventDefault();
  closePopover();
  emit("apply");
}

function toggleArchived(): void {
  props.filters.archived = !props.filters.archived;
  emit("apply");
}

function toggleDeep(): void {
  props.filters.deep = !props.filters.deep;
  emit("apply");
}

function rescan(): void {
  closePopover();
  emit("rescan");
}

function onDocumentClick(event: MouseEvent): void {
  if (!openKind.value) return;
  const target = event.target as Node | null;
  if (!target) return;
  if (popoverEl.value?.contains(target)) return;
  if ((event.target as HTMLElement | null)?.closest(".chip")) return;
  closePopover();
}

function onResize(): void {
  if (openKind.value) positionPopover();
}

const projects = ref<string[]>([]);
const projectMessage = ref("");
const projectCache = new Map<string, string[]>();
let projectsController: AbortController | null = null;

async function loadProjects(): Promise<void> {
  const key = JSON.stringify({
    harness: props.filters.harness,
    archived: props.filters.archived,
  });
  if (projectCache.has(key)) {
    projects.value = projectCache.get(key) || [];
    projectMessage.value = "";
    return;
  }
  if (projectsController) projectsController.abort();
  const controller = new AbortController();
  projectsController = controller;
  projectMessage.value = t("loadingProjects");
  try {
    const data = await fetchProjects(
      { harness: props.filters.harness, archived: props.filters.archived },
      controller.signal,
    );
    if (projectsController !== controller) return;
    projects.value = data.projects;
    projectCache.set(key, data.projects);
    projectMessage.value = "";
  } catch (error) {
    if (isAbortError(error)) return;
    if (projectsController !== controller) return;
    projects.value = [];
    projectMessage.value = error instanceof Error ? error.message : t("projectsLoadFailed");
  } finally {
    if (projectsController === controller) projectsController = null;
  }
}

const filteredProjects = computed(() => {
  const needle = props.filters.cwd.trim().toLowerCase();
  const list = needle
    ? projects.value.filter((path) => path.toLowerCase().includes(needle))
    : projects.value;
  return list.slice(0, 100);
});

onMounted(() => {
  document.addEventListener("click", onDocumentClick);
  window.addEventListener("resize", onResize);
});

onBeforeUnmount(() => {
  document.removeEventListener("click", onDocumentClick);
  window.removeEventListener("resize", onResize);
  if (projectsController) projectsController.abort();
});

defineExpose({ closePopover, isPopoverOpen });
</script>

<template>
  <div class="filter-bar">
    <button
      :ref="registerAnchor('agent')"
      class="chip"
      :class="{ 'is-active': Boolean(filters.harness) }"
      type="button"
      aria-haspopup="menu"
      :aria-expanded="openKind === 'agent' ? 'true' : 'false'"
      @click="togglePopover('agent')"
    >
      <span>{{ agentChipLabel }}</span>
      <Icon name="chevron-down" size="sm" />
    </button>
    <button
      :ref="registerAnchor('since')"
      class="chip"
      :class="{ 'is-active': Boolean(filters.since) }"
      type="button"
      aria-haspopup="menu"
      :aria-expanded="openKind === 'since' ? 'true' : 'false'"
      @click="togglePopover('since')"
    >
      <span>{{ sinceChipLabel }}</span>
      <Icon name="chevron-down" size="sm" />
    </button>
    <button
      :ref="registerAnchor('project')"
      class="chip"
      :class="{ 'is-active': Boolean(filters.cwd) }"
      type="button"
      aria-haspopup="menu"
      :aria-expanded="openKind === 'project' ? 'true' : 'false'"
      @click="togglePopover('project')"
    >
      <Icon name="folder" size="sm" />
      <span>{{ projectChipLabel }}</span>
      <Icon name="chevron-down" size="sm" />
    </button>
    <button
      :ref="registerAnchor('options')"
      class="chip"
      :class="{ 'is-active': optionsActive }"
      type="button"
      aria-haspopup="menu"
      :aria-expanded="openKind === 'options' ? 'true' : 'false'"
      @click="togglePopover('options')"
    >
      <Icon name="sliders" size="sm" />
      <span>{{ t("moreOptions") }}</span>
      <Icon name="chevron-down" size="sm" />
    </button>
  </div>

  <div
    v-if="openKind"
    ref="popoverEl"
    class="popover"
    role="menu"
    :style="popoverStyle"
  >
    <template v-if="openKind === 'agent'">
      <p class="popover-title">{{ t("chooseAgent") }}</p>
      <button
        class="pop-option"
        :class="{ 'is-active': !filters.harness }"
        type="button"
        role="menuitemradio"
        :aria-checked="!filters.harness ? 'true' : 'false'"
        @click="chooseAgent('')"
      >
        <Icon name="layers" size="sm" />
        <span class="pop-option__label">{{ t("allAgents") }}</span>
        <Icon name="check" size="sm" class="pop-option__check" />
      </button>
      <button
        v-for="row in harnessOptions"
        :key="row.name"
        class="pop-option"
        :class="{ 'is-active': filters.harness === row.name }"
        type="button"
        role="menuitemradio"
        :aria-checked="filters.harness === row.name ? 'true' : 'false'"
        @click="chooseAgent(row.name)"
      >
        <span class="pop-option__label">{{ harnessLabel(row.name) }}</span>
        <Icon name="check" size="sm" class="pop-option__check" />
      </button>
    </template>

    <template v-else-if="openKind === 'since'">
      <p class="popover-title">{{ t("chooseTime") }}</p>
      <button
        v-for="option in sinceOptions"
        :key="option || 'any'"
        class="pop-option"
        :class="{ 'is-active': filters.since === option }"
        type="button"
        role="menuitemradio"
        :aria-checked="filters.since === option ? 'true' : 'false'"
        @click="chooseSince(option)"
      >
        <span class="pop-option__label">{{ sinceLabel(option) }}</span>
        <Icon name="check" size="sm" class="pop-option__check" />
      </button>
    </template>

    <template v-else-if="openKind === 'project'">
      <p class="popover-title">{{ t("chooseProject") }}</p>
      <input
        v-model="filters.cwd"
        class="pop-input"
        type="text"
        :placeholder="t('projectPathHint')"
        :aria-label="t('chooseProject')"
        spellcheck="false"
        @keydown="applyFromInput"
      >
      <div class="pop-divider"></div>
      <p class="popover-title">{{ t("suggestedProjects") }}</p>
      <p v-if="projectMessage" class="pop-message">{{ projectMessage }}</p>
      <template v-else>
        <button
          class="pop-option"
          :class="{ 'is-active': !filters.cwd }"
          type="button"
          role="menuitemradio"
          :aria-checked="!filters.cwd ? 'true' : 'false'"
          @click="chooseProject('')"
        >
          <span class="pop-option__label">{{ t("allProjects") }}</span>
          <Icon name="check" size="sm" class="pop-option__check" />
        </button>
        <button
          v-for="path in filteredProjects"
          :key="path"
          class="pop-option"
          :class="{ 'is-active': filters.cwd === path }"
          type="button"
          role="menuitemradio"
          :aria-checked="filters.cwd === path ? 'true' : 'false'"
          :title="path"
          @click="chooseProject(path)"
        >
          <Icon name="folder" size="sm" />
          <span class="pop-option__label">{{ shortPath(path) }}</span>
          <Icon name="check" size="sm" class="pop-option__check" />
        </button>
        <p v-if="!filteredProjects.length" class="pop-message">{{ t("noProjects") }}</p>
      </template>
      <div class="pop-divider"></div>
      <button class="pop-option" type="button" @click="clearProject">
        <Icon name="x" size="sm" />
        <span class="pop-option__label">{{ t("clearProject") }}</span>
      </button>
    </template>

    <template v-else>
      <p class="popover-title">{{ t("optionsTitle") }}</p>
      <button
        class="pop-switch-row"
        type="button"
        role="switch"
        :aria-checked="filters.archived ? 'true' : 'false'"
        @click="toggleArchived"
      >
        <span>{{ t("includeArchived") }}</span>
        <span class="switch" aria-hidden="true"></span>
      </button>
      <button
        class="pop-switch-row"
        type="button"
        role="switch"
        :aria-checked="filters.deep ? 'true' : 'false'"
        @click="toggleDeep"
      >
        <span>{{ t("deepSearch") }} <span class="section-tag">{{ t("slower") }}</span></span>
        <span class="switch" aria-hidden="true"></span>
      </button>
      <div class="pop-divider"></div>
      <button class="pop-option" type="button" @click="rescan">
        <Icon name="refresh" size="sm" :class="{ 'is-spinning': refreshLoading }" />
        <span class="pop-option__label">{{ t("rescan") }}</span>
      </button>
    </template>
  </div>
</template>
