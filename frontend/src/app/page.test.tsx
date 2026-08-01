import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import WeeklyOverview from "@/app/page";
import { getCurrentPortfolio, listEvidence, listRuns, runWeeklyReview } from "@/lib/api";
import { evidenceFixture, portfolioFixture, weeklyRunFixture } from "@/test/fixtures";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return {
    ...actual,
    getCurrentPortfolio: vi.fn(),
    listEvidence: vi.fn(),
    listRuns: vi.fn(),
    runWeeklyReview: vi.fn(),
  };
});

describe("WeeklyOverview", () => {
  beforeEach(() => {
    vi.mocked(getCurrentPortfolio).mockResolvedValue(portfolioFixture);
    vi.mocked(listEvidence).mockResolvedValue([evidenceFixture]);
    vi.mocked(listRuns).mockResolvedValue([weeklyRunFixture]);
    vi.mocked(runWeeklyReview).mockResolvedValue(weeklyRunFixture);
  });

  it("loads the current portfolio and latest persisted recommendation", async () => {
    render(<WeeklyOverview />);

    expect(screen.getByRole("heading", { name: "每周组合体检" })).toBeInTheDocument();
    expect(await screen.findByText("组合风险仍在 IPS 边界内。")).toBeInTheDocument();
    expect(screen.getByText("Apple")).toBeInTheDocument();
    expect(screen.getByText(/SEC EDGAR/)).toBeInTheDocument();
    expect(screen.queryByText(/立即买入|立即卖出|全仓|清仓/)).not.toBeInTheDocument();
  });

  it("runs a new weekly review from the page", async () => {
    const user = userEvent.setup();
    render(<WeeklyOverview />);

    await user.click(screen.getByRole("button", { name: "运行新体检" }));

    expect(runWeeklyReview).toHaveBeenCalledOnce();
    expect(await screen.findByText("体检已完成")).toBeInTheDocument();
  });
});
