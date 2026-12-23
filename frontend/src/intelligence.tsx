import { useState } from "react";
import { ShoppingBag, Boxes, RotateCcw, Wallet } from "lucide-react";
import { useApi, Table, Chart, Cards, Status, pct, fmt, type Row } from "./ui";
function Bars({ rows, title, k }: { rows: Row[]; title: string; k: string }) {
  const points = [...rows].sort((a, b) =>
    String(a[k]).localeCompare(String(b[k])),
  );
  if (k === "month")
    return (
      <Chart
        title={title}
        percent
        series={["Observed", "Predicted"].map((name, i) => ({
          name,
          x: points.map((v) => v.month),
          y: points.map((v) => (i ? v.Expected / v.Items : v.Rate)),
          mode: "lines+markers",
          line: { width: 3, dash: i ? "dot" : "solid" },
          marker: { size: 8 },
          hovertemplate: "%{x} · %{y:.1%}",
        }))}
      />
    );
  if (k === "category") {
    points.sort((a, b) => a.Rate - b.Rate);
    return (
      <Chart
        title={title}
        percent
        horizontal
        series={[
          {
            type: "bar",
            orientation: "h",
            marker: { color: "#6366ce" },
            x: points.map((v) => v.Rate),
            y: points.map((v) => v.category),
            customdata: points.map((v) => fmt(v.Items)),
            hovertemplate:
              "%{y} · %{x:.1%} · %{customdata} items<extra></extra>",
          },
        ]}
      />
    );
  }
  return (
    <Chart
      title={title}
      percent
      series={[
        {
          type: "bar",
          x: points.map((r) => String(r[k])),
          y: points.map((r) => r.Rate),
          hovertext: points.map((r) => fmt(r.Items) + " items"),
        },
      ]}
    />
  );
}
function Interval({ title, data }: { title: string; data?: Row }) {
  return (
    <article>
      <h2>{title}</h2>
      {data ? (
        <>
          {pct(data.gap)} rate difference · 95% CI [{pct(data.low)},{" "}
          {pct(data.high)}] · p {data.p < 0.001 ? "< 0.001" : data.p.toFixed(3)}
          <p>
            Customer-clustered normal approximation. Exploratory association,
            sensitive to product mix and repeated filtering.
          </p>
        </>
      ) : (
        "Insufficient variation or sample size."
      )}
    </article>
  );
}
export function Intelligence({
  query,
  customer,
  home = false,
}: {
  home?: boolean;
  query: string;
  customer: boolean;
}) {
  const [article, select] = useState("");
  const { value: d, error } = useApi(
    "v2/insights?" + query + "&article=" + article,
  );
  if (!d) return <Status error={error} />;
  if (!d.count) return <article>No items match these filters.</article>;
  return (
    <>
      <Cards
        items={[
          ["Orders", d.orders, "Distinct baskets", ShoppingBag],
          ["Items", d.count, "Selected lines", Boxes],
          ["Returned %", d.rate, "Observed item rate", RotateCcw],
          ["Value at risk", d.value, "Expected returned merchandise", Wallet],
        ]}
      />
      {home ? (
        <>
          <div className="pair">
            <Bars rows={d.month} k="month" title="Monthly item return rate" />
            <Bars
              rows={d.categories}
              k="category"
              title="Item return rate by group"
            />
          </div>
          <article className="note">
            <h2>Review priorities</h2>
            {fmt(d.high)} orders contain at least one selected item at 50% risk
            or higher. The model expects {fmt(d.expected)} returned units.
            {d.volume.length > 0 &&
              " Inspect " +
                d.volume[0].articleID +
                " first. It has the most recorded returns among products with at least 30 items (" +
                d.volume[0].Returns +
                " units). Check fit guidance before testing changes."}{" "}
            Value at risk is gross merchandise value, before costs or recovery.
            Monthly points cover selected days only.
          </article>
        </>
      ) : customer ? (
        <>
          <div className="pair">
            <Bars
              rows={d.segment}
              k="segment"
              title="First purchase day vs repeat"
            />
            <Bars
              rows={d.cohort}
              k="cohort"
              title="Returns by first purchase month"
            />
          </div>
          <Interval title="Repeat minus first-day rate" data={d.repeatTest} />
          <h2>Recency, frequency and monetary segments</h2>
          <small>
            Selected activity only. Mean days since last order at period end,
            orders, gross spend and returned units per customer. Upper spend
            starts at median. Cohorts use first observed eligible purchase.
          </small>
          <Table rows={d.rfm} />
          <h2>First purchase cohorts</h2>
          <Table rows={d.cohort} />
        </>
      ) : (
        <>
          <div className="pair">
            <Bars
              rows={d.discountBand}
              k="discountBand"
              title="Return rate by markdown"
            />
            <Bars rows={d.month} k="month" title="Monthly return rate" />
          </div>
          <Interval
            title="Discount above 20% vs remaining items"
            data={d.discountTest}
          />
          <h2>Product priority · select a code to inspect variants</h2>
          <small>
            Minimum 30 items. Ranked by the lower 95% Wilson bound under item
            independence. Repeat purchases can increase uncertainty. Value is
            expected returned merchandise.
          </small>
          <Table
            rows={d.products.map((r: Row) => ({
              ...r,
              articleID: (
                <button onClick={() => select(r.articleID)}>
                  {r.articleID}
                </button>
              ),
            }))}
          />
          <div className="bar">
            <h2>{article || "All products"} · most common variants</h2>
            {article && (
              <button onClick={() => select("")}>Clear selection</button>
            )}
          </div>
          {article && (
            <Interval
              title="Selected article vs other items · unadjusted after ranking"
              data={d.articleTest}
            />
          )}
          <div className="pair">
            <Bars rows={d.sizeCode} k="sizeCode" title="Size codes" />
            <Bars rows={d.colorCode} k="colorCode" title="Color codes" />
          </div>
          <h2>Largest recorded return volumes · eligible products</h2>
          <Table rows={d.volume} />
        </>
      )}
    </>
  );
}
export function Optimizer({ query }: { query: string }) {
  const [s, set] = useState<Record<string, number>>({
    budget: 500,
    cost: 1,
    effect: 10,
    friction: 0,
    threshold: 50,
    damage: 12,
    margin: 35,
    handling: 2,
  });
  const { value: d, error } = useApi(
    "v2/optimize?" +
      query +
      "&" +
      new URLSearchParams(Object.entries(s).map(([k, v]) => [k, String(v)])),
  );
  return (
    <>
      <article>
        <h2>Optional guidance · one contact per basket</h2>
        <div className="inputs">
          {Object.keys(s).map((k, i) => (
            <label key={k}>
              {
                [
                  "Budget",
                  "Cost per contact",
                  "Return reduction %",
                  "Lost demand %",
                  "Risk cutoff %",
                  "Depreciation %",
                  "Margin %",
                  "Handling per item",
                ][i]
              }
              <input
                type="number"
                min={k === "cost" ? 0.01 : 0}
                max={[1e7, 1000, 100, 100, 100, 100, 100, 1000][i]}
                step={k === "threshold" ? 1 : 0.01}
                value={s[k]}
                onChange={(e) => set({ ...s, [k]: Number(e.target.value) })}
              />
            </label>
          ))}
        </div>
      </article>
      {!d ? (
        <Status error={error} />
      ) : d.count ? (
        <>
          <Table rows={d.choices} />
          <Chart
            title="Projected net benefit in monetary units"
            series={[
              {
                type: "bar",
                x: d.choices.map((r: Row) => r.Strategy),
                y: d.choices.map((r: Row) => r.Net),
              },
            ]}
          />
          <article>
            Net value ranks positive expected benefits under the budget. Highest
            risk uses maximum item risk above the cutoff. Break-even cost is per
            contact. Demand loss approximates friction as forgone gross
            contribution. Only selected items contribute. Shared shipping
            excluded. Assumptions require a controlled trial. Never restrict
            legitimate returns.
          </article>
        </>
      ) : (
        <article>No matching orders.</article>
      )}
    </>
  );
}
export function Lab() {
  const { value: r, error } = useApi("v2/model");
  const [cut, set] = useState(50),
    [feature, choose] = useState("items"),
    [cost, change] = useState(1),
    [gain, adjust] = useState(3);
  if (!r) return <Status error={error} />;
  const t = r.thresholds[cut - 1];
  const benefit = (x: Row) => x.returns * gain - x.contacts * cost;
  const best = [...r.thresholds].sort((a, b) => benefit(b) - benefit(a))[0];
  const keys = Object.keys(r.correlation);
  return (
    <>
      <article>
        <h2>{r.best} · basket model v2</h2>Tree selected by validation Brier for
        native TreeSHAP. Last row uses the held-out test period. Calibration
        check Brier {r.calibration[0].toFixed(5)} raw vs{" "}
        {r.calibration[1].toFixed(5)} mapped. Lower wins. Classification at 50%.
      </article>
      <Table
        rows={[
          ...Object.keys(r.validation).map((Model) => ({
            Model,
            ...r.validation[Model],
          })),
          { Model: r.best + " · test", ...r.test },
        ]}
      />
      <div className="pair">
        <Chart
          title="Test calibration · observed by predicted"
          percent
          series={[
            { x: r.reliability[0], y: r.reliability[1], name: "Observed" },
            { x: [0, 1], y: [0, 1], name: "Ideal" },
          ]}
        />
        <Chart
          title="Test items by probability band (%)"
          series={[
            {
              type: "bar",
              x: r.hist.map((_: number, i: number) => i * 5 + 2.5),
              y: r.hist,
            },
          ]}
        />
      </div>
      <article>
        <h2>Decision threshold · calibration holdout</h2>
        <label>
          Risk cutoff {cut}%
          <input
            type="range"
            min="1"
            max="100"
            value={cut}
            onChange={(e) => set(+e.target.value)}
          />
        </label>
        <div className="inputs">
          <label>
            Cost per flagged item
            <input
              type="number"
              min={0}
              value={cost}
              onChange={(e) => change(Math.max(0, +e.target.value))}
            />
          </label>
          <label>
            Assumed benefit per true positive
            <input
              type="number"
              min={0}
              value={gain}
              onChange={(e) => adjust(Math.max(0, +e.target.value))}
            />
          </label>
        </div>
        Precision {pct(t.precision)} · Recall {pct(t.recall)} ·{" "}
        {fmt(t.contacts)} flags · Scenario net {fmt(benefit(t))}.{" "}
        {benefit(best) > 0
          ? "Highest estimated net at " + best.cutoff + "%"
          : "No intervention preferred"}
        .
      </article>
      <Chart
        title="Precision and recall by cutoff (%)"
        percent
        series={["precision", "recall"].map((name) => ({
          name,
          x: r.thresholds.map((v: Row) => v.cutoff),
          y: r.thresholds.map((v: Row) => v[name]),
        }))}
      />
      <label>
        Dependence feature
        <select value={feature} onChange={(e) => choose(e.target.value)}>
          {Object.keys(r.dependence).map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
      </label>
      <div className="pair">
        <Chart
          title="Mean absolute SHAP · raw output"
          horizontal
          series={[
            {
              type: "bar",
              orientation: "h",
              x: Object.values(r.importance),
              y: Object.keys(r.importance),
            },
          ]}
        />
        <Chart
          title={"SHAP contribution vs " + feature}
          series={[
            {
              mode: "markers",
              x: r.dependence[feature][0],
              y: r.dependence[feature][1],
              marker: { opacity: 0.45 },
            },
          ]}
        />
      </div>
      <h2>Training correlations · Pearson</h2>
      <Table
        rows={keys.map((k) => ({
          Feature: k,
          ...Object.fromEntries(
            keys.map((j) => {
              const v = r.correlation[k][j];
              return [
                j,
                <span
                  style={{
                    padding: 6,
                    background:
                      (v < 0 ? "rgba(218,131,69," : "rgba(0,150,140,") +
                      Math.abs(v) * 0.45 +
                      ")",
                  }}
                >
                  {v.toFixed(2)}
                </span>,
              ];
            }),
          ),
        }))}
      />
      <h2>XGBoost ablation · validation Brier</h2>
      <Table
        rows={Object.keys(r.ablation).map((Removed) => ({
          Removed,
          Brier: r.ablation[Removed],
          Delta: (r.ablation[Removed] - r.validation.XGBoost.Brier).toFixed(5),
        }))}
      />
      <h2>Optuna · mean Brier across three expanding windows</h2>
      <Table rows={r.trials} />
    </>
  );
}
