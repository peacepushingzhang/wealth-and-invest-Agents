import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { AppShell } from "@/components/app-shell";

describe("AppShell", () => {
  it("provides the primary research navigation on desktop and mobile", () => {
    render(
      <AppShell>
        <h1>每周概览</h1>
      </AppShell>,
    );

    expect(screen.getByRole("heading", { name: "每周概览" })).toBeInTheDocument();
    expect(
      screen.getAllByRole("link", { name: /Agent Registry/ }),
    ).toHaveLength(2);
    expect(screen.getByRole("navigation", { name: "主导航" })).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "移动导航" })).toBeInTheDocument();
  });
});
