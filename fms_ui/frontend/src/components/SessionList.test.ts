import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";

import SessionList from "@/components/SessionList.vue";
import type { SearchStatus, SessionSummaryDTO } from "@/types";

import { summary } from "@/testing/fixtures";

function withUpdated(ref: string, hoursAgo: number): SessionSummaryDTO {
  return {
    ...summary(ref),
    updated: new Date(Date.now() - hoursAgo * 3600000).toISOString(),
  };
}

function mountList(sessions: SessionSummaryDTO[], status: SearchStatus = "done", compact = false) {
  return mount(SessionList, {
    props: { sessions, selectedRef: null, compact, status },
  });
}

describe("SessionList", () => {
  it("groups sessions by today, this week, and earlier", () => {
    const wrapper = mountList([
      withUpdated("qoder-cn:aaaa", 2),
      withUpdated("qoder-cn:bbbb", 48),
      withUpdated("qoder-cn:cccc", 24 * 30),
    ]);
    const labels = wrapper.findAll(".group-label").map((el) => el.text());
    expect(labels).toEqual(["Today", "This Week", "Earlier"]);
    expect(wrapper.findAll(".session-card")).toHaveLength(3);
  });

  it("shows skeleton cards while searching instead of stale results", () => {
    const wrapper = mountList([withUpdated("qoder-cn:aaaa", 1)], "searching");
    expect(wrapper.findAll(".skeleton-card").length).toBeGreaterThan(0);
    expect(wrapper.findAll(".session-card")).toHaveLength(0);
  });

  it("offers a clear-filters action from the empty state", async () => {
    const wrapper = mountList([]);
    expect(wrapper.text()).toContain("No sessions found");
    await wrapper.find(".text-link").trigger("click");
    expect(wrapper.emitted("clearFilters")).toHaveLength(1);
  });

  it("marks the selected session", () => {
    const first = withUpdated("qoder-cn:aaaa", 1);
    const wrapper = mount(SessionList, {
      props: { sessions: [first], selectedRef: first.ref, compact: false, status: "done" },
    });
    expect(wrapper.find(".session-card.is-selected").exists()).toBe(true);
  });

  it("renders one line per session in compact mode: logo, title, time", () => {
    const wrapper = mountList([withUpdated("qoder-cn:aaaa", 1)], "done", true);
    const line = wrapper.find(".session-card__line");
    expect(line.exists()).toBe(true);
    expect(line.find(".app-icon").exists()).toBe(true);
    expect(line.find(".session-card__title").exists()).toBe(true);
    expect(line.find("time").exists()).toBe(true);
    // No second line: agent name, preview, and path footer stay hidden.
    expect(line.find(".session-card__agent").exists()).toBe(false);
    expect(wrapper.find(".session-card__preview").exists()).toBe(false);
    expect(wrapper.find(".session-card__footer").exists()).toBe(false);
  });
});
