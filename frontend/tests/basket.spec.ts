import { test, expect } from "@playwright/test";
const demo = process.env.RETURNLENS_TEST_DEMO === "1";
test.use({
  channel: process.platform === "win32" ? "msedge" : undefined,
  baseURL: demo
    ? "http://127.0.0.1:" + (process.env.PORT || "8197")
    : "http://127.0.0.1:8000",
});
test("Basket intelligence, optimization and CSV validation", async ({
  page,
}) => {
  test.setTimeout(120000);
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  if (demo)
    await expect(page.locator(".demo-banner")).toContainText("Synthetic demo");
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
  const columns = await (await page.request.get("/api/v2/schema")).json();
  if (demo) {
    await page.getByText("Try a fictional basket").click();
    await expect(page.getByText("Export predictions CSV")).toBeVisible();
  } else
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
    path: demo
      ? "test-results/synthetic.pdf"
      : "../reports/ReturnLens-executive.pdf",
    landscape: true,
    printBackground: true,
  });
  expect(errors).toEqual([]);
});
