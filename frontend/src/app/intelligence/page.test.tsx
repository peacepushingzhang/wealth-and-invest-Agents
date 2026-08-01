import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import IntelligencePage from "@/app/intelligence/page";
import { listRuns, runDailyIntelligence } from "@/lib/api";
import { weeklyRunFixture } from "@/test/fixtures";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, listRuns: vi.fn(), runDailyIntelligence: vi.fn() };
});

describe("IntelligencePage", () => {
  beforeEach(() => {
    vi.mocked(listRuns).mockResolvedValue([]);
    vi.mocked(runDailyIntelligence).mockResolvedValue({
      ...weeklyRunFixture,
      run: { ...weeklyRunFixture.run, kind: "daily_intelligence" },
    });
  });

  it("runs daily intelligence and displays agent findings", async () => {
    const user = userEvent.setup();
    render(<IntelligencePage />);

    await user.click(screen.getByRole("button", { name: "立即运行" }));

    expect(runDailyIntelligence).toHaveBeenCalledOnce();
    expect(await screen.findByText("备用金与投资期限约束已核验。")).toBeInTheDocument();
  });
});
