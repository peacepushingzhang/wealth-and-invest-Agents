import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { EvidenceInspector } from "@/components/evidence-inspector";
import { demoEvidence } from "@/data/demo";

describe("EvidenceInspector", () => {
  it("opens evidence details and exposes provenance fields", async () => {
    const user = userEvent.setup();
    render(<EvidenceInspector items={demoEvidence} />);

    await user.click(screen.getByRole("button", { name: "查看证据 01" }));

    const dialog = screen.getByRole("dialog", { name: "证据检查器" });
    expect(dialog).toBeInTheDocument();
    expect(within(dialog).getByText("SEC EDGAR")).toBeInTheDocument();
    expect(within(dialog).getByText("S1 · 正式披露")).toBeInTheDocument();
    expect(within(dialog).getAllByText(/2026-07-25/)).toHaveLength(2);

    await user.click(screen.getByRole("button", { name: "关闭证据检查器" }));
    expect(
      screen.queryByRole("dialog", { name: "证据检查器" }),
    ).not.toBeInTheDocument();
  });
});
