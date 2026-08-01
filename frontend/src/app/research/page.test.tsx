import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import ResearchPage from "@/app/research/page";
import { listEvidence, listRuns, runSecurityResearch, saveDecision } from "@/lib/api";
import { decisionFixture, evidenceFixture, securityRunFixture } from "@/test/fixtures";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return {
    ...actual,
    listEvidence: vi.fn(),
    listRuns: vi.fn(),
    runSecurityResearch: vi.fn(),
    saveDecision: vi.fn(),
  };
});

describe("ResearchPage", () => {
  beforeEach(() => {
    vi.mocked(listEvidence).mockResolvedValue([evidenceFixture]);
    vi.mocked(listRuns).mockResolvedValue([]);
    vi.mocked(runSecurityResearch).mockResolvedValue(securityRunFixture);
    vi.mocked(saveDecision).mockResolvedValue(decisionFixture);
  });

  it("runs security research and records a human decision", async () => {
    const user = userEvent.setup();
    render(<ResearchPage />);

    await user.type(screen.getByLabelText("输入证券代码"), "AAPL");
    await user.click(screen.getByRole("button", { name: "开始研究" }));

    expect(runSecurityResearch).toHaveBeenCalledWith(
      expect.objectContaining({ target: "AAPL", market: "US" }),
    );
    expect(await screen.findByText("增长质量尚可，但需要等待下一份正式披露。")).toBeInTheDocument();

    await user.type(screen.getByLabelText("决策理由"), "等待下一次正式披露后复核。");
    await user.click(screen.getByRole("button", { name: "记录为暂缓" }));

    expect(saveDecision).toHaveBeenCalledOnce();
    expect(await screen.findByText("决策已记录")).toBeInTheDocument();
  });
});
