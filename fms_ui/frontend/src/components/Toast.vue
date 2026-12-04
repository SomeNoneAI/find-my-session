<script setup lang="ts">
import { t } from "@/i18n";
import { useToast } from "@/composables/useToast";

import Icon from "./Icon.vue";

const { toasts, dismissToast } = useToast();
</script>

<template>
  <div class="toast-stack" aria-live="polite" aria-atomic="false">
    <div
      v-for="item in toasts"
      :key="item.id"
      class="toast"
      :class="{ 'is-leaving': item.leaving }"
      role="status"
    >
      <Icon name="check" />
      <span class="toast-message">{{ item.message }}</span>
      <button
        v-if="item.sticky"
        class="toast-close"
        type="button"
        :aria-label="t('dismiss')"
        @click="dismissToast(item.id)"
      >
        {{ t("dismiss") }}
      </button>
    </div>
  </div>
</template>
