import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import PortfolioPage from "@/app/portfolio/page";
import { getCurrentPortfolio, getInvestmentPolicy, importPortfolioCsv } from "@/lib/api";
import { portfolioFixture } from "@/test/fixtures";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return {
    ...actual,
    getCurrentPortfolio: vi.fn(),
    getInvestmentPolicy: vi.fn(),
    importPortfolioCsv: vi.fn(),
  };
});

describe("PortfolioPage", () => {
  beforeEach(() => {
    vi.mocked(getCurrentPortfolio).mockResolvedValue(portfolioFixture);
    vi.mocked(getInvestmentPolicy).mockResolvedValue(null);
    vi.mocked(importPortfolioCsv).mockResolvedValue(portfolioFixture);
  });

  it("renders the persisted portfolio instead of demo holdings", async () => {
    render(<PortfolioPage />);

    expect(await screen.findByText("Apple")).toBeInTheDocument();
    expect(screen.getByText("¥3,000")).toBeInTheDocument();
  });

  it("imports a CSV through the live API", async () => {
    const user = userEvent.setup();
    render(<PortfolioPage />);
    const file = new File(
      ["ticker,name,market,asset_type,quantity,market_value,currency\nAAPL,Apple,US,equity,10,2200,USD"],
      "portfolio.csv",
      { type: "text/csv" },
    );

    await user.upload(screen.getByLabelText("选择持仓 CSV"), file);
    await user.click(screen.getByRole("button", { name: "导入持仓" }));

    expect(importPortfolioCsv).toHaveBeenCalledWith(
      file,
      expect.objectContaining({ baseCurrency: "CNY" }),
    );
    expect(await screen.findByText("持仓导入成功")).toBeInTheDocument();
  });
});
