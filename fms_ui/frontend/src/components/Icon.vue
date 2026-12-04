<script setup lang="ts">
export type IconName =
  | "archive"
  | "arrow-right"
  | "chart"
  | "check"
  | "chevron-down"
  | "chevron-left"
  | "clock"
  | "copy"
  | "folder"
  | "layers"
  | "moon"
  | "refresh"
  | "search"
  | "sidebar"
  | "sliders"
  | "sparkles"
  | "sun"
  | "terminal"
  | "x";

const props = withDefaults(
  defineProps<{
    name: IconName;
    size?: "sm" | "lg";
  }>(),
  { size: undefined },
);

// Single-path icons inlined from the apple.html prototype sprite so the Vue
// build stays a single bundle without an external sprite document.
const PATHS: Record<IconName, string> = {
  archive:
    '<rect x="3.5" y="4.5" width="17" height="4" rx="1.2"/><path d="M5.2 8.5v9a2 2 0 0 0 2 2h9.6a2 2 0 0 0 2-2v-9M10 12.5h4"/>',
  "arrow-right": '<path d="M5 12h13M13 6.5l5.5 5.5-5.5 5.5"/>',
  chart: '<path d="M4 19.5h16M6.5 16V9.5M11.5 16V5M16.5 16v-4"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
  "chevron-down": '<path d="m6 9.5 6 6 6-6"/>',
  "chevron-left": '<path d="m14.5 5.5-6 6.5 6 6.5"/>',
  clock: '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
  copy: '<rect x="8" y="8" width="11" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H7a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h1"/>',
  folder:
    '<path d="M3.5 7.5A2 2 0 0 1 5.5 5.5h4l2 2h7a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2Z"/>',
  layers:
    '<path d="m12 3.5 8.5 4.5L12 12.5 3.5 8 12 3.5Z"/><path d="m3.5 12.5 8.5 4.5 8.5-4.5M3.5 16.5 12 21l8.5-4.5"/>',
  moon: '<path d="M20.2 13.8A8.2 8.2 0 0 1 10.2 3.8a8.2 8.2 0 1 0 10 10Z"/>',
  refresh: '<path d="M20 7.5V12h-4.5"/><path d="M18.6 16.2A8 8 0 1 1 19.7 9L20 12"/>',
  search: '<circle cx="10.7" cy="10.7" r="6.4"/><path d="m15.4 15.4 4.3 4.3"/>',
  sidebar: '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><path d="M9.2 4.5v15"/>',
  sliders: '<path d="M4 7h10M18 7h2M4 17h3M11 17h9M15 4.5v5M8 14.5v5"/>',
  sparkles:
    '<path d="m12 3 1.7 5.1L19 10l-5.3 1.9L12 17l-1.7-5.1L5 10l5.3-1.9L12 3Z"/><path d="m18.6 16.2.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7.7-2Z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6l1.4 1.4M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/>',
  terminal:
    '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><path d="m7.5 9.5 3 2.5-3 2.5M12.5 15h4"/>',
  x: '<path d="m6.5 6.5 11 11M17.5 6.5l-11 11"/>',
};
</script>

<template>
  <svg
    class="icon"
    :class="size === 'sm' ? 'icon--sm' : size === 'lg' ? 'icon--lg' : ''"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.65"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    v-html="PATHS[props.name]"
  ></svg>
</template>
