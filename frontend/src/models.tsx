import { useState } from "react";
import { Chart, Table, useApi, Status, pct, type Row } from "./ui";

export function Predictor({ r }: { r: Row }) {
  const [baseline, pin] = useState<number>();
  const [payload, set] = useState<Row>();
  const { value, error } = useApi(payload ? "predict" : "", payload);
  return (
    <div className="pair">
      <article>
        <h2>Order details</h2>
        <form
          onChange={() => set(undefined)}
          onSubmit={(e) => {
            e.preventDefault();
            const data = Object.fromEntries(new FormData(e.currentTarget));
            const { otherSpend, ...rest } = data;
            set({ ...rest, total: Number(rest.price) + Number(otherSpend) });
          }}
        >
          {["category", "payment"].map((k) => (
            <label key={k}>
              {k}
              <select name={k}>
                {r[k].map((v: string) => (
                  <option key={v}>{v}</option>
                ))}
              </select>
            </label>
          ))}
          <div className="inputs">
            {Object.entries({
              price: 40,
              discount: 10,
              items: 1,
              otherSpend: 0,
              sizes: 1,
              colors: 1,
              diversity: 1,
              voucher: 0,
              season: 1,
              popularity: 0,
              prior: 0,
              avgSpend: 0,
              recency: -1,
              tenure: 0,
            }).map(([k, v], i) => (
              <label key={k}>
                {
                  [
                    "Item price",
                    "Discount (%)",
                    "Basket units",
                    "Other items total",
                    "Sizes of article",
                    "Colors of article",
                    "Product groups",
                    "Voucher (0 or 1)",
                    "Month (1 to 12)",
                    "Earlier article units",
                    "Prior orders",
                    "Mean prior spend",
                    "Days since last",
                    "Days since first",
                  ][i]
                }
                <input
                  required
                  type="number"
                  name={k}
                  defaultValue={v}
                  step={
                    ["price", "discount", "otherSpend", "avgSpend"].includes(k)
                      ? 0.01
                      : 1
                  }
                  min={
                    k === "discount"
                      ? -1000
                      : k === "recency"
                        ? -1
                        : k === "price"
                          ? 0.01
                          : [
                                "season",
                                "sizes",
                                "colors",
                                "items",
                                "diversity",
                              ].includes(k)
                            ? 1
                            : 0
                  }
                  max={
                    k === "season"
                      ? 12
                      : k === "voucher"
                        ? 1
                        : k === "discount"
                          ? 99.99
                          : undefined
                  }
                />
              </label>
            ))}
          </div>
          <small>
            For one item set other spend to zero. For repeat customers enter
            positive earlier spend and days. History excludes today. Use -1 days
            since last for a new customer.
          </small>
          <button className="primary">Estimate risk</button>
        </form>
      </article>
      <div className="stack">
        {!payload ? (
          <article>Select order details to run {r.best}.</article>
        ) : value ? (
          <>
            <article>
              <small>Estimated return probability</small>
              <strong>{pct(value.risk)}</strong>
              <button onClick={() => pin(value.risk)}>
                Set comparison baseline
              </button>
              {baseline !== undefined && (
                <p>
                  Baseline {pct(baseline)} | Change{" "}
                  {((value.risk - baseline) * 100).toFixed(2)} percentage points
                </p>
              )}
              <small>
                Change basket details and estimate again. Differences describe
                associations only.
              </small>
              <h2>
                {value.risk >= 0.5
                  ? "High"
                  : value.risk >= 0.25
                    ? "Moderate"
                    : "Low"}{" "}
                risk
              </h2>
              {value.risk >= 0.25
                ? "Offer optional sizing guidance and confirm product details."
                : "Keep standard support available."}
            </article>
            <Chart
              title="SHAP contributions · positive raises raw model score"
              horizontal
              series={[
                {
                  type: "bar",
                  orientation: "h",
                  x: Object.values(value.contributions),
                  y: Object.keys(value.contributions),
                },
              ]}
            />
          </>
        ) : (
          <Status error={error} />
        )}
      </div>
    </div>
  );
}

export function Review({ r }: { r: Row }) {
  const key =
    (r.synthetic ? "ReturnLens.demo.review." : "ReturnLens.review.baskets.") +
    r.splits[2][1];
  const [done, set] = useState<string[]>(
    JSON.parse(localStorage.getItem(key) || "[]"),
  );
  return (
    <>
      <article>
        <h2>Human review · full test period</h2>Highest Isolation Forest scores
        from the top 1% of unusual profiles. Z measures deviation from the
        cohort return rate in binomial standard deviations. Small samples are
        noisy. Verify context with a person. No fraud or wardrobing
        determination is possible.
      </article>
      <Table
        rows={r.queue.map((row: Row) => {
          const id = row.customerID,
            checked = done.includes(id);
          return {
            ...row,
            Review: (
              <button
                onClick={() => {
                  const next = checked
                    ? done.filter((x) => x !== id)
                    : [...done, id];
                  set(next);
                  localStorage.setItem(key, JSON.stringify(next));
                }}
              >
                {checked ? "Reviewed ✓" : "Mark reviewed"}
              </button>
            ),
          };
        })}
      />
    </>
  );
}

export function Performance({ r }: { r: Row }) {
  const [group, choose] = useState("Month");
  const [feature, select] = useState("risk");
  const changes = r.changes.filter((x: Row) => x.Feature === feature);
  const monthly = r.stability.filter((x: Row) => x.Group === "Month");
  return (
    <>
      <article>
        <h2>
          {r.best} |{" "}
          {r.synthetic ? "Synthetic monitoring" : "Historical monitoring"}
        </h2>
        Validation reference from March 23 to May 31, 2015. Test ROC-AUC{" "}
        {r.test.ROC.toFixed(3)}, Brier {r.test.Brier.toFixed(4)}. June includes
        only four test days. Metrics use item outcomes at a 50% cutoff. Open
        Model lab for experiments.
      </article>
      <div className="pair">
        {["roc", "pr"].map((k) => (
          <Chart
            key={k}
            title={
              k === "roc"
                ? "ROC | false positive vs true positive"
                : "Precision by recall"
            }
            series={Object.keys(r.curves).map((name) => ({
              name,
              x: r.curves[name][k][0],
              y: r.curves[name][k][1],
              mode: "lines",
            }))}
          />
        ))}
        <Chart
          title="Monthly observed and predicted rates"
          percent
          series={["Observed", "Predicted"].map((name) => ({
            name,
            x: monthly.map((v: Row) => v.Segment),
            y: monthly.map((v: Row) => v[name]),
            mode: "lines+markers",
          }))}
        />
        <Chart
          title={"Distribution shift | " + feature}
          series={["PSI", "KS"].map((name) => ({
            name,
            x: changes.map((v: Row) => v.Month),
            y: changes.map((v: Row) => v[name]),
            type: "bar",
          }))}
        />
      </div>
      <article>
        <label>
          Drift feature
          <select value={feature} onChange={(e) => select(e.target.value)}>
            {Array.from(
              new Set<string>(r.changes.map((v: Row) => v.Feature)),
            ).map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
        Population stability index (PSI) compares shares in reference quantile
        bins. KS measures the largest gap between cumulative distributions.
        Larger values signal more shift. Seasonality and product mix can also
        explain changes.{" "}
        {r.synthetic
          ? "Simulated comparisons only."
          : "Historical comparisons only."}
      </article>
      <Table
        rows={changes.map((v: Row) => ({
          ...v,
          PSI: v.PSI.toFixed(5),
          KS: v.KS.toFixed(5),
        }))}
      />
      <label>
        Performance breakdown
        <select value={group} onChange={(e) => choose(e.target.value)}>
          {["Month", "Category", "Customer"].map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
      </label>
      <Table
        rows={[
          { Group: "Reference", Segment: "Validation", ...r.reference },
          ...r.stability.filter((v: Row) => v.Group === group),
        ]}
      />
      <h2>Test confusion matrix</h2>
      <Table
        rows={r.matrix.map((a: number[], i: number) => ({
          Actual: i ? "Returned" : "Kept",
          "Predicted kept": a[0],
          "Predicted returned": a[1],
        }))}
      />
    </>
  );
}
