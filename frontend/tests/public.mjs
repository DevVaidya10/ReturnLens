import { chromium } from "@playwright/test";
import assert from "node:assert/strict";

const browser = await chromium.launch({ channel: "msedge" });
try {
  const page = await browser.newPage();
  await page.goto("http://127.0.0.1:" + (process.env.PORT || "8000"));
  await page.getByLabel("Orders", { exact: true }).fill("1");
  await page.getByLabel("Sales before returns").fill("100");
  await page.getByLabel("Returned items", { exact: true }).fill("1");
  await page.getByLabel("Returned value").fill("101");
  await page.getByText("Compare policies").click();
  await page.getByRole("alert").waitFor();
  await page.getByLabel("Returned value").fill("20");
  await page.getByText("Compare policies").click();
  await page.getByText(/Profit parity/).waitFor();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForFunction(() => document.documentElement.scrollWidth <= 390);
  await page.getByText("Reset assumptions").click();
  assert.equal(await page.getByText(/Profit parity/).count(), 0);
  console.log("Public calculator browser checks passed");
} finally {
  await browser.close();
}
