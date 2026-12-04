import { describe, expect, it } from "vitest";

import { harnessLabel, isFoldable, shortPath } from "@/utils";

describe("harnessLabel", () => {
  it("maps internal harness ids to formal product names", () => {
    expect(harnessLabel("claude-code")).toBe("Claude Code");
    expect(harnessLabel("kimi-code")).toBe("Kimi Code");
    expect(harnessLabel("codebuddy-cn")).toBe("CodeBuddy CN");
    expect(harnessLabel("omp")).toBe("Oh My Pi");
    expect(harnessLabel("qwen")).toBe("Qwen Code");
  });

  it("falls back to the raw id for unknown harnesses", () => {
    expect(harnessLabel("future-agent")).toBe("future-agent");
  });
});

describe("shortPath", () => {
  it("keeps short paths and truncates deep ones to the last two segments", () => {
    expect(shortPath("/Users/example")).toBe("/Users/example");
    expect(shortPath("/Users/example/Projects/app")).toBe("…/Projects/app");
    expect(shortPath("")).toBe("No project recorded");
  });
});

describe("isFoldable", () => {
  it("folds long text and leaves short text unfolded", () => {
    expect(isFoldable("line\n".repeat(20))).toBe(true);
    expect(isFoldable("short")).toBe(false);
  });
});
