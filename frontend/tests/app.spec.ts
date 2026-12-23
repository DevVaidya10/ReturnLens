import { test, expect } from "@playwright/test";
const demo = process.env.RETURNLENS_TEST_DEMO === "1";
test.use({
  channel: process.platform === "win32" ? "msedge" : undefined,
  baseURL: demo
    ? "http://127.0.0.1:" + (process.env.PORT || "8197")
    : "http://127.0.0.1:8000",
});
test("ReturnLens workflows", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  if (demo)
    await expect(page.locator(".demo-banner")).toContainText("Synthetic demo");
  const visit = async (title: string) =>
    page.getByTitle(title, { exact: true }).click();
  await expect(page.locator(".js-plotly-plot")).toHaveCount(2);
  await page.getByLabel("Product group").selectOption({ index: 1 });
  await expect(page.locator(".js-plotly-plot")).toHaveCount(2);
  await visit("Risk predictor");
  await page.getByText("Estimate risk").click();
  await expect(page.getByText("Estimated return probability")).toBeVisible();
  await page.getByText("Set comparison baseline").click();
  await page.getByLabel("Basket units").fill("2");
  await page.getByLabel("Other items total").fill("20");
  await page.getByText("Estimate risk").click();
  await expect(page.getByText(/percentage points/)).toBeVisible();
  await visit("Pattern review");
  await page.getByText("Mark reviewed").first().click();
  await page.getByText("Reviewed ✓").first().click();
  await visit("Financial losses");
  await expect(page.getByText("Estimated cost breakdown")).toBeVisible();
  await visit("Policy simulator");
  await page.getByLabel("Demand reduction %").fill("10");
  await expect(page.getByText(/Profit parity/)).toBeVisible();
  await visit("Model performance");
  await expect(page.locator(".js-plotly-plot")).toHaveCount(4);
  await page.getByLabel("Drift feature").selectOption("price");
  await page.getByLabel("Performance breakdown").selectOption("Category");
  await expect(page.getByText("Distribution shift | price")).toBeVisible();
  await visit("Data explorer");
  await page.getByRole("button", { name: "price" }).click();
  await page.getByLabel("Search order ID").fill("missing");
  await expect(page.getByText("No matching records")).toBeVisible();
  const download = page.waitForEvent("download");
  await page.getByText("Group CSV").click();
  expect((await download).suggestedFilename()).toContain("ReturnLens");
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.getByLabel("Toggle navigation")).toHaveAttribute(
    "aria-expanded",
    "false",
  );
  await page.getByLabel("Toggle navigation").click();
  await visit("Executive overview");
  await expect(page.locator(".js-plotly-plot")).toHaveCount(2);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});
