import { useState } from "react";
import { useApi, Table, Cards, Status, Chart, type Row } from "./ui";
export function Batch() {
  const { value: m, error } = useApi("v2/model");
  const { value: columns, error: schemaError } = useApi("v2/schema");
  const [result, set] = useState<Row>(),
    [message, show] = useState("");
  if (!m || !columns) return <Status error={error || schemaError} />;
  async function score(file: File) {
    set(undefined);
    show("Scoring items…");
    try {
      if (file.size > 1000000) throw Error("Maximum size is 1 MB.");
      const response = await fetch("/api/v2/batch", {
        method: "POST",
        body: file,
      });
      const json = await response.json();
      if (!response.ok) throw Error(json.detail);
      set(json);
      show("");
    } catch (e) {
      show(String(e));
    }
  }
  const rows: Row[] = result?.rows || [];
  const csv = rows.length
    ? [
        Object.keys(rows[0]).join(","),
        ...rows.map((r) => Object.values(r).join(",")),
      ].join("\n")
    : "";
  const values = Object.values<number>(result?.shap || {});
  let running = 0;
  const bases = values.map((v) => {
    const previous = running;
    running += v;
    return previous;
  });
  return (
    <>
      <article>
        <h2>Score complete baskets · {m.best}</h2>
        <p>
          UTF-8 CSV · up to 5,000 distinct single-unit lines · 1 MB. Use
          alphanumeric codes and anonymous IDs. Processed locally in memory.
        </p>
        <a
          download="ReturnLens-template.csv"
          href={"data:text/csv," + encodeURIComponent(columns.join(",") + "\n")}
        >
          Download CSV header
        </a>
        <details>
          <summary>Fields and supported values</summary>One row per item. Price
          and RRP must be positive. Voucher is 0 or 1. Season is month 1–12.
          Prior is earlier order count, avgSpend is mean earlier basket value,
          recency and tenure count days since last and first purchase. For a new
          customer use 0, 0, -1, 0 respectively. Popularity counts previous
          article lines. Exclude the purchase day from all history.
          <p>Category · {m.levels.category.join(", ")}</p>Payment ·{" "}
          {m.levels.payment.join(", ")}
        </details>
        <label>
          Choose orders CSV
          <input
            disabled={message === "Scoring items…"}
            type="file"
            accept=".csv"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) score(f);
              e.target.value = "";
            }}
          />
        </label>
        <p role="status">{message}</p>
      </article>
      {result && (
        <>
          <Cards
            items={[
              [
                "Orders",
                new Set(rows.map((r) => r.orderID)).size,
                "Complete baskets",
              ],
              [
                "High-risk orders",
                new Set(rows.filter((r) => r.risk >= 0.5).map((r) => r.orderID))
                  .size,
                "Any item ≥ 50%",
              ],
              [
                "Expected units",
                rows.reduce((s, r) => s + r.risk, 0),
                "Rounded",
              ],
              [
                "Exposure",
                rows.reduce((s, r) => s + r.exposure, 0),
                "Handling and value loss",
              ],
            ]}
          />
          <small>
            Exposure assumes 2 per returned item plus 35% margin and 12%
            depreciation. Order totals repeat per line. Shipping excluded.
            Preview shows up to 100 lines.
          </small>
          <a
            href={"data:text/csv;charset=utf-8," + encodeURIComponent(csv)}
            download="ReturnLens-predictions.csv"
          >
            Export predictions CSV
          </a>
          <Table rows={rows.slice(0, 100)} />
          <Chart
            title="First item · cumulative SHAP from baseline"
            horizontal
            series={[
              {
                type: "bar",
                orientation: "h",
                base: bases,
                x: values,
                y: Object.keys(result.shap),
                marker: {
                  color: values.map((v) => (v > 0 ? "#6464d9" : "#008c80")),
                },
              },
            ]}
          />
          <small>
            Each step adds to the previous contribution, starting at zero
            relative to the tree baseline. Values are before calibration in raw
            model units.
          </small>
        </>
      )}
    </>
  );
}
