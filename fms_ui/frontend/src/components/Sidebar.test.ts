import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";

import Sidebar from "@/components/Sidebar.vue";

function harnessOptions() {
  return [
    { name: "claude-code", status: "ready", variants: "desktop", store: "store", aliases: "" },
    { name: "codex", status: "ready", variants: "desktop", store: "store", aliases: "" },
  ];
}

function mountSidebar(props: Partial<{ quick: "all" | "recent" | "archived"; activeHarness: string; compact: boolean }> = {}) {
  return mount(Sidebar, {
    props: {
      quick: "all",
      activeHarness: "",
      harnessOptions: harnessOptions(),
      compact: false,
      ...props,
    },
  });
}

describe("Sidebar", () => {
  it("renders quick nav, agents, and the compact switch", () => {
    const wrapper = mountSidebar();
    const labels = wrapper.findAll(".side-item__label").map((el) => el.text());
    expect(labels).toEqual([
      "All Sessions",
      "Last 7 Days",
      "Archived",
      "All Agents",
      "Claude Code",
      "Codex",
    ]);
    expect(wrapper.find(".toggle-row").attributes("role")).toBe("switch");
  });

  it("highlights the active quick nav and agent", () => {
    const wrapper = mountSidebar({ quick: "recent", activeHarness: "codex" });
    const items = wrapper.findAll(".side-item");
    expect(items[1].classes()).toContain("is-active");
    expect(items[5].classes()).toContain("is-active");
    expect(items[0].classes()).not.toContain("is-active");
    expect(items[4].classes()).not.toContain("is-active");
  });

  it("emits quick, agent, and compact changes", async () => {
    const wrapper = mountSidebar();
    const items = wrapper.findAll(".side-item");
    await items[2].trigger("click");
    expect(wrapper.emitted("quickChanged")).toEqual([["archived"]]);
    await items[4].trigger("click");
    expect(wrapper.emitted("agentChanged")).toEqual([["claude-code"]]);
    await wrapper.find(".toggle-row").trigger("click");
    expect(wrapper.emitted("compactChanged")).toEqual([[true]]);
  });
});
