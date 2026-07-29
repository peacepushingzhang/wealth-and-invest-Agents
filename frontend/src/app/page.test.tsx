import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import WeeklyOverview from "@/app/page";

describe("WeeklyOverview", () => {
  it("communicates recommendation grade and evidence gaps without trade commands", () => {
    render(<WeeklyOverview />);

    expect(screen.getByRole("heading", { name: "每周组合体检" })).toBeInTheDocument();
    expect(screen.getAllByText("观察")).not.toHaveLength(0);
    expect(screen.getByText("证据缺口")).toBeInTheDocument();
    expect(screen.queryByText(/立即买入|立即卖出|全仓|清仓/)).not.toBeInTheDocument();
  });
});
