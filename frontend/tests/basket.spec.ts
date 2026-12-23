import { test, expect } from "@playwright/test";
test.use({ channel: "msedge" });
test("Basket intelligence, optimization and CSV validation", async ({
  page,
}) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("http://127.0.0.1:8000/");
  const visit = async (title: string) =>
    page.getByTitle(title, { exact: true }).click();
  await visit("Customer intelligence");
  await expect(page.getByText("First purchase cohorts")).toBeVisible({
    timeout: 30000,
  });
  await page.getByLabel("Toggle theme").click();
  await visit("Product intelligence");
  await page.locator("td button").first().click();
  await page.getByText("Clear selection").click();
  await visit("Impact optimizer");
  await page.getByLabel("Budget").fill("30");
  await expect(page.getByRole("cell", { name: "Highest risk" })).toBeVisible({
    timeout: 15000,
  });
  await visit("Bulk predictions");
  const file = page.locator("input[type=file]");
  const upload = (text: string) =>
    file.setInputFiles({
      name: "test.csv",
      mimeType: "text/csv",
      buffer: Buffer.from(text),
    });
  await upload("invalid");
  await expect(page.getByText(/exact CSV header/)).toBeVisible();
  const columns = await (
    await page.request.get("http://127.0.0.1:8000/api/v2/schema")
  ).json();
  await upload(
    columns.join(",") +
      "\no1,a1,M,red,PG1,BPRG,35,40,0,1,0,0,-1,0,0\no1,a1,L,red,PG1,BPRG,35,40,0,1,0,0,-1,0,0",
  );
  await expect(page.getByText("Export predictions CSV")).toBeVisible({
    timeout: 20000,
  });
  await visit("Model lab");
  await page.getByLabel(/Risk cutoff/).fill("35");
  await expect(page.getByText(/Risk cutoff 35/)).toBeVisible();
  await page.getByLabel("Dependence feature").selectOption("price");
  await expect(page.getByText("SHAP contribution vs price")).toBeVisible();
  await page.getByLabel("Toggle theme").click();
  await visit("Executive overview");
  await expect(page.locator(".js-plotly-plot")).toHaveCount(2);
  await page.pdf({
    path: "../reports/ReturnLens-executive.pdf",
    landscape: true,
    printBackground: true,
  });
  expect(errors).toEqual([]);
});
