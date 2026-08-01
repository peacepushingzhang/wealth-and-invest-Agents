import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import DecisionsPage from "@/app/decisions/page";
import { listDecisions } from "@/lib/api";
import { decisionFixture } from "@/test/fixtures";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, listDecisions: vi.fn() };
});

describe("DecisionsPage", () => {
  beforeEach(() => {
    vi.mocked(listDecisions).mockResolvedValue([decisionFixture]);
  });

  it("loads persisted human decisions", async () => {
    render(<DecisionsPage />);

    expect(await screen.findByText("等待下一次正式披露后复核。")).toBeInTheDocument();
    expect(screen.getByText("暂缓")).toBeInTheDocument();
  });
});
