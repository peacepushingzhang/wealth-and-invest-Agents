import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import SourcesPage from "@/app/settings/sources/page";
import { getIntegrationStatus } from "@/lib/api";

vi.mock("@/lib/api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/api")>();
  return { ...actual, getIntegrationStatus: vi.fn() };
});

describe("SourcesPage", () => {
  beforeEach(() => {
    vi.mocked(getIntegrationStatus).mockResolvedValue({
      runtime: {
        runtime_id: "deterministic",
        configured: true,
        available: true,
        ready: true,
        detail: "evidence_governed_deterministic",
        version: null,
      },
      providers: [
        {
          provider_id: "sec_edgar",
          tier: "S1",
          configured: false,
          available: true,
          detail: "SEC_USER_AGENT",
        },
        {
          provider_id: "fred",
          tier: "S1",
          configured: true,
          available: true,
          detail: "FRED_API_KEY",
        },
      ],
    });
  });

  it("shows backend-reported runtime and provider readiness", async () => {
    render(<SourcesPage />);

    expect(await screen.findByText("确定性证据引擎")).toBeInTheDocument();
    expect(screen.getByText("SEC EDGAR")).toBeInTheDocument();
    expect(screen.getByText("需要配置")).toBeInTheDocument();
    expect(screen.getAllByText("可运行")).toHaveLength(2);
    expect(screen.getByText("SEC_USER_AGENT")).toBeInTheDocument();
  });
});
