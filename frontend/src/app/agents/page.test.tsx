import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import AgentsPage from "@/app/agents/page";
import { agents } from "@/data/agents";
import { listAgents } from "@/lib/api";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, listAgents: vi.fn() };
});

describe("AgentsPage", () => {
  beforeEach(() => {
    vi.mocked(listAgents).mockResolvedValue(
      agents.map((agent) => ({
        agent_id: agent.id,
        display_name: agent.label,
        category: "research",
        responsibility: agent.responsibility,
        input_contract: agent.input,
        output_contract: agent.output,
        activation_rule: "由工作流显式启用",
        evidence_tiers: [],
        markets: [],
        default_workflows: [],
        non_goals: [agent.boundary],
      })),
    );
  });

  it("shows all stable agent ids and their modification boundary", async () => {
    render(<AgentsPage />);

    expect(await screen.findAllByTestId("agent-row")).toHaveLength(18);
    expect(screen.getByText("wealth_planner")).toBeInTheDocument();
    expect(screen.getByText("research_judge")).toBeInTheDocument();
    expect(screen.getByText("reviewer")).toBeInTheDocument();
    expect(
      screen.getByRole("columnheader", { name: "非职责 / 修改入口" }),
    ).toBeInTheDocument();
  });
});
