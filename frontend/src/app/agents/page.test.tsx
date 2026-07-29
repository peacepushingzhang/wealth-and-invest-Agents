import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import AgentsPage from "@/app/agents/page";

describe("AgentsPage", () => {
  it("shows all stable agent ids and their modification boundary", () => {
    render(<AgentsPage />);

    expect(screen.getAllByTestId("agent-row")).toHaveLength(18);
    expect(screen.getByText("wealth_planner")).toBeInTheDocument();
    expect(screen.getByText("research_judge")).toBeInTheDocument();
    expect(screen.getByText("reviewer")).toBeInTheDocument();
    expect(
      screen.getByRole("columnheader", { name: "非职责 / 修改入口" }),
    ).toBeInTheDocument();
  });
});
