import { afterEach, describe, expect, it, vi } from "vitest";

import {
  getIntegrationStatus,
  getCurrentPortfolio,
  listRuns,
  runSecurityResearch,
} from "@/lib/api";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("WealthPilot API client", () => {
  it("returns null when no portfolio has been imported", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify({ detail: "Portfolio not found" }), {
        status: 404,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await expect(getCurrentPortfolio()).resolves.toBeNull();
    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/portfolio/current",
      expect.objectContaining({ cache: "no-store" }),
    );
  });

  it("loads integration readiness from the backend", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(
        JSON.stringify({ runtime: { runtime_id: "deterministic" }, providers: [] }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);

    await getIntegrationStatus();

    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/integrations/status",
      expect.objectContaining({ cache: "no-store" }),
    );
  });

  it("filters persisted runs by workflow kind", async () => {
    const fetchMock = vi.fn().mockResolvedValue(
      new Response("[]", {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await listRuns("weekly_review", 5);

    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/runs?kind=weekly_review&limit=5",
      expect.objectContaining({ cache: "no-store" }),
    );
  });

  it("posts a typed security research request", async () => {
    const result = {
      run: { run_id: "run-1", status: "completed" },
      findings: [],
      recommendation: null,
    };
    const fetchMock = vi.fn().mockResolvedValue(
      new Response(JSON.stringify(result), {
        status: 201,
        headers: { "Content-Type": "application/json" },
      }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await runSecurityResearch({
      target: "AAPL",
      market: "US",
      analysis_as_of: "2026-07-28T12:00:00.000Z",
      include_sentiment: false,
      historical: false,
    });

    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/runs/security-research",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          target: "AAPL",
          market: "US",
          analysis_as_of: "2026-07-28T12:00:00.000Z",
          include_sentiment: false,
          historical: false,
        }),
      }),
    );
  });
});
