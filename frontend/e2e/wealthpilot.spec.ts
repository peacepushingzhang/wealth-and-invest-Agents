import { expect, test } from "@playwright/test";

const apiBase = "http://127.0.0.1:8000";
const analysisAsOf = "2026-07-28T12:00:00+00:00";

test("portfolio to weekly review, evidence, decision, and retrospective", async ({
  page,
  request,
}) => {
  const portfolio = await request.post(`${apiBase}/portfolio/import`, {
    data: {
      as_of: analysisAsOf,
      holdings: [
        {
          ticker: "AAPL",
          name: "Apple",
          market: "US",
          asset_type: "equity",
          quantity: 10,
          market_value: 2200,
          currency: "USD",
        },
      ],
      cash: 800,
    },
  });
  expect(portfolio.status()).toBe(201);

  const evidence = await request.post(`${apiBase}/evidence/manual`, {
    data: {
      market: "US",
      ticker_or_scope: "AAPL",
      source_tier: "S1",
      source_name: "SEC EDGAR",
      source_kind: "filing",
      title: "Apple 10-Q",
      url: "https://www.sec.gov/edgar/search/",
      published_at: "2026-07-25T08:00:00+00:00",
      available_as_of: "2026-07-25T08:00:00+00:00",
      raw_text: "Authorized demo excerpt for the WealthPilot end-to-end test.",
      claim_type: "verified_fact",
      license_scope: "demo",
      retrieved_at: analysisAsOf,
    },
  });
  expect(evidence.status()).toBe(201);

  const weekly = await request.post(`${apiBase}/runs/weekly-review`, {
    data: { analysis_as_of: analysisAsOf, has_new_earnings: true },
  });
  expect(weekly.status()).toBe(201);
  const result = await weekly.json();
  expect(result.run.status).toBe("completed");
  expect(result.recommendation.recommendation_id).toBeTruthy();

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "每周组合体检" })).toBeVisible();
  await page.getByRole("button", { name: "查看证据 01" }).click();
  await expect(page.getByRole("dialog", { name: "证据检查器" })).toContainText(
    "SEC EDGAR",
  );

  await page.goto("/research");
  await page.getByLabel("输入证券代码").fill("AAPL");
  await page.getByRole("button", { name: "开始研究" }).click();
  await expect(page.getByRole("status")).toContainText("证券研究已完成");
  await page.getByLabel("决策理由").fill("等待下一次正式披露后复核。");
  await page.getByRole("button", { name: "记录为暂缓" }).click();
  await expect(page.getByRole("status")).toContainText("决策已记录");

  const decisions = await request.get(`${apiBase}/decisions`);
  expect(decisions.status()).toBe(200);
  const decisionLog = (await decisions.json()).find(
    (item: { rationale: string }) => item.rationale === "等待下一次正式披露后复核。",
  );
  expect(decisionLog?.decision_id).toBeTruthy();

  const review = await request.get(
    `${apiBase}/reviews/${decisionLog.decision_id}`,
  );
  expect(review.status()).toBe(200);
  expect((await review.json()).status).toBe("pending_outcome");

  await page.goto("/decisions");
  await expect(page.getByRole("heading", { name: "决策复盘" })).toBeVisible();
  await expect(page.getByText("暂缓").first()).toBeVisible();
  await expect(page.getByText("等待下一次正式披露后复核。").first()).toBeVisible();
});

test("mobile layout uses bottom navigation and full-screen evidence", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");

  await expect(page.getByRole("navigation", { name: "移动导航" })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "主导航" })).toBeHidden();
  await page.getByRole("button", { name: "查看证据 01" }).click();

  const drawer = page.getByRole("dialog", { name: "证据检查器" });
  await expect(drawer).toBeVisible();
  await expect(drawer).toHaveCSS("width", "390px");
});
