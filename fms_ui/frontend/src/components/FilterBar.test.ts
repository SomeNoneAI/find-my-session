import { afterEach, describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";

import FilterBar from "@/components/FilterBar.vue";
import type { SearchFilters } from "@/types";

import { stubFetch } from "@/testing/fixtures";

function filters(overrides: Partial<SearchFilters> = {}): SearchFilters {
  return {
    query: "",
    harness: "",
    cwd: "",
    since: "",
    archived: false,
    deep: false,
    ...overrides,
  };
}

function harnessOptions() {
  return [
    { name: "claude-code", status: "ready", variants: "desktop", store: "store", aliases: "" },
    { name: "codex", status: "ready", variants: "desktop", store: "store", aliases: "" },
  ];
}

function mountBar(options: { filters?: Partial<SearchFilters> } = {}) {
  return mount(FilterBar, {
    props: {
      filters: filters(options.filters),
      harnessOptions: harnessOptions(),
      refreshLoading: false,
    },
    attachTo: document.body,
  });
}

afterEach(() => {
  document.body.innerHTML = "";
});

describe("FilterBar", () => {
  it("opens the agent popover and applies the chosen harness", async () => {
    const wrapper = mountBar();
    const chips = wrapper.findAll(".chip");
    await chips[0].trigger("click");
    expect(wrapper.find(".popover").exists()).toBe(true);

    const options = wrapper.findAll(".pop-option");
    expect(options.length).toBe(3); // all agents + two harnesses
    await options[2].trigger("click");
    expect(wrapper.props("filters").harness).toBe("codex");
    expect(wrapper.emitted("apply")).toHaveLength(1);
    expect(wrapper.find(".popover").exists()).toBe(false);
  });

  it("marks the chip active only when its filter is set", async () => {
    const wrapper = mountBar({ filters: { since: "7d" } });
    const chips = wrapper.findAll(".chip");
    expect(chips[0].classes()).not.toContain("is-active");
    expect(chips[1].classes()).toContain("is-active");
    expect(chips[3].classes()).not.toContain("is-active");
  });

  it("toggles search options from the options popover and reapplies", async () => {
    const wrapper = mountBar();
    await wrapper.findAll(".chip")[3].trigger("click");
    const rows = wrapper.findAll(".pop-switch-row");
    await rows[1].trigger("click");
    expect(wrapper.props("filters").deep).toBe(true);
    expect(wrapper.emitted("apply")).toHaveLength(1);
  });

  it("lists suggested projects in the project popover and picks one", async () => {
    stubFetch((url) => {
      if (url.startsWith("/api/projects")) {
        return { projects: ["/Users/example/app", "/Users/example/lib"], revision: 1, refreshing: false };
      }
      return {};
    });
    const wrapper = mountBar();
    await wrapper.findAll(".chip")[2].trigger("click");
    await new Promise((resolve) => setTimeout(resolve, 0));
    await wrapper.vm.$nextTick();

    const options = wrapper.findAll(".pop-option");
    expect(options.length).toBe(4); // all projects + two suggestions + clear
    await options[2].trigger("click");
    expect(wrapper.props("filters").cwd).toBe("/Users/example/lib");
    expect(wrapper.emitted("apply")).toHaveLength(1);
    expect(wrapper.find(".popover").exists()).toBe(false);
  });

  it("emits rescan from the options popover", async () => {
    const wrapper = mountBar();
    await wrapper.findAll(".chip")[3].trigger("click");
    const rescanRow = wrapper
      .findAll(".pop-option")
      .find((el) => el.text().includes("Rescan"));
    await rescanRow!.trigger("click");
    expect(wrapper.emitted("rescan")).toHaveLength(1);
    expect(wrapper.find(".popover").exists()).toBe(false);
  });
});
