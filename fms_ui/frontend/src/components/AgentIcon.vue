<script setup lang="ts">
import { computed, ref } from "vue";

const props = withDefaults(
  defineProps<{
    harness: string;
    size?: "" | "md" | "lg";
  }>(),
  { size: "" },
);

// Shipped logo files under /harness-logos/ (see fms_ui/frontend/public).
// Anything outside this set renders the gradient glyph instead of 404ing.
const KNOWN_LOGOS = new Set([
  "antigravity",
  "antigravity-cli",
  "claude-code",
  "cline",
  "codearts-agent",
  "codex",
  "cursor",
  "deepseek",
  "gemini-cli",
  "grok-build",
  "kimi-code",
  "minimax-code",
  "omp",
  "opencode",
  "pi",
  "qoder",
  "qoder-cn",
  "qwen",
  "workbuddy",
  "workbuddy-cn",
  "zcode",
]);

const failed = ref(false);

const logoSrc = computed(() =>
  KNOWN_LOGOS.has(props.harness) ? `/harness-logos/${props.harness}-64.png` : "",
);

const glyph = computed(() => {
  const letter = (props.harness || "?").trim().charAt(0).toUpperCase();
  return letter || "?";
});

// Deterministic gradient per harness name so the glyph fallback is stable.
const hue = computed(() => {
  let hash = 0;
  for (const ch of props.harness) hash = (hash * 31 + ch.charCodeAt(0)) % 360;
  return hash;
});

const gradient = computed(
  () =>
    `linear-gradient(145deg, hsl(${hue.value} 72% 60%), hsl(${hue.value} 62% 42%))`,
);
</script>

<template>
  <span
    class="app-icon"
    :class="[size ? `app-icon--${size}` : '', { 'app-icon--logo': logoSrc && !failed }]"
    :style="{ '--app-icon-bg': gradient }"
    aria-hidden="true"
  >
    <img
      v-if="logoSrc && !failed"
      class="app-icon__img"
      :src="logoSrc"
      alt=""
      @error="failed = true"
    >
    <template v-else>{{ glyph }}</template>
  </span>
</template>
