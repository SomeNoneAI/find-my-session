import { readonly, ref } from "vue";

export interface ToastItem {
  id: number;
  message: string;
  sticky: boolean;
  leaving: boolean;
}

const toasts = ref<ToastItem[]>([]);
let nextId = 0;
const timers = new Map<number, ReturnType<typeof setTimeout>>();

function removeToast(id: number): void {
  const timer = timers.get(id);
  if (timer) clearTimeout(timer);
  timers.delete(id);
  toasts.value = toasts.value.filter((toast) => toast.id !== id);
}

function dismissToast(id: number): void {
  const toast = toasts.value.find((item) => item.id === id);
  if (!toast || toast.leaving) return;
  const timer = timers.get(id);
  if (timer) clearTimeout(timer);
  timers.delete(id);
  toast.leaving = true;
  setTimeout(() => removeToast(id), 300);
}

function showToast(message: string, options: { sticky?: boolean } = {}): void {
  const id = (nextId += 1);
  const sticky = options.sticky === true;
  toasts.value = [...toasts.value, { id, message, sticky, leaving: false }];
  if (!sticky) timers.set(id, setTimeout(() => dismissToast(id), 2600));
}

export function useToast() {
  return {
    toasts: readonly(toasts),
    showToast,
    dismissToast,
  };
}
