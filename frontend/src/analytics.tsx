import { useState } from "react";
import { Cards, Chart, Table, Status, useApi, pct, fmt, type Row } from "./ui";
import { Download } from "lucide-react";
export const defaults: Record<string, number> = {
  outbound: 4,
  pickup: 5,
  inspection: 2,
  margin: 35,
  depreciation: 12,
  fee: 3,
  eligible: 50,
  reduction: 10,
  demand: 2,
};
const labels = [
  "Outbound shipping",
  "Pickup per returned item",
  "Inspection & packing",
  "Contribution margin %",
  "Depreciation %",
  "Fee per returned item",
  "Eligible returns %",
  "Relative return reduction %",
  "Demand reduction %",
];
export function Inputs({
  settings,
  set,
  policy,
}: {
  settings: typeof defaults;
  set: (x: typeof defaults) => void;
  policy: boolean;
}) {
  return (
    <article>
      <h2>
        Per-item return fees and costs | Scenario assumptions · monetary units
      </h2>
      <div className="inputs">
        {Object.keys(defaults)
          .slice(0, policy ? 9 : 5)
          .map((k, i) => (
            <label key={k}>
              {labels[i]}
              <input
                type="number"
                value={settings[k]}
                min={0}
                max={labels[i].includes("%") ? 100 : 1000}
                step="any"
                onChange={(e) =>
                  set({ ...settings, [k]: Number(e.target.value) })
                }
              />
            </label>
          ))}
      </div>
      <button type="button" onClick={() => set(defaults)}>
        Reset assumptions
      </button>
    </article>
  );
}
export function Financial({
  d,
  policy,
  aggregate = false,
}: {
  d: Row;
  policy: boolean;
  aggregate?: boolean;
}) {
  const { current: c, alt: a, full } = d;
  const x = Array.from({ length: 101 }, (_, i) => i);
  const threshold = full === 0 ? NaN : 1 - c.profit / full;
  return policy ? (
    <>
      <Cards
        items={[
          ["Alternative profit", a.profit, "Current " + fmt(c.profit)],
          ["Potential savings", a.profit - c.profit, "Change in contribution"],
          ["Expected returned items", a.returns, "Current " + fmt(c.returns)],
          ["Demand lost", c.orders - a.orders, "Orders forgone"],
        ]}
      />
      <Chart
        title="Profit change by demand reduction (%)"
        series={[
          {
            x,
            y: x.map((i) => full * (1 - i / 100) - c.profit),
            mode: "lines",
          },
        ]}
      />
      <article>
        Profit parity{" "}
        {threshold >= 0 && threshold <= 1
          ? "at " + pct(threshold) + " demand reduction"
          : full === 0 && c.profit === 0
            ? "at all demand levels"
            : "outside the feasible range"}
        . Expected fee recovery {fmt(a.recovery)}. These are hypothetical
        changes to {aggregate ? "entered totals" : "model estimates"}. Exempt
        protected returns and preserve all customer rights.
      </article>
    </>
  ) : (
    <>
      <Cards
        items={[
          ["Estimated exposure", c.exposure, "All listed costs"],
          [
            aggregate ? "Returned items" : "Expected returned items",
            c.returns,
            aggregate ? "Entered total" : "Sum of probabilities",
          ],
          ["Estimated profit", c.profit, "After listed costs"],
          ["Orders", d.count, "Selected cohort"],
        ]}
      />
      <Chart
        title="Estimated cost breakdown"
        horizontal
        series={[
          {
            type: "bar",
            orientation: "h",
            x: Object.values(c.costs),
            y: Object.keys(c.costs),
          },
        ]}
      />
      <article>
        {aggregate ? (
          "Shipping applies per order. Pickup and inspection apply per returned item. Lost margin and depreciation use the returned value."
        ) : (
          <>
            Outbound shipping is charged once per basket and allocated equally
            across its items. Pickup and inspection use predicted return counts.
            Depreciation and lost margin use price weighted by return
            probability.
          </>
        )}
      </article>
    </>
  );
}
export function Explorer({
  query,
  d,
  report,
}: {
  query: string;
  d: Row;
  report: Row;
}) {
  const [q, search] = useState(""),
    [page, go] = useState(0),
    [sort, order] = useState("risk"),
    [desc, reverse] = useState(true);
  const { value, error } = useApi(
    "orders?" +
      query +
      "&" +
      new URLSearchParams({ q, page: String(page), sort, desc: String(desc) }),
  );
  const csv = [
    (report.synthetic ? "source," : "") + "category,items,observed,predicted",
    ...d.groups.map(
      (g: Row) =>
        (report.synthetic ? "synthetic," : "") + Object.values(g).join(","),
    ),
  ].join("\n");
  return (
    <>
      <article>
        <h2>Source quality · eligible basket cohort</h2>
        <div className="inputs">
          {Object.entries(report.quality).map(([k, v]) => (
            <span key={k}>
              {k} <b>{fmt(Number(v))}</b>
            </span>
          ))}
        </div>
      </article>
      <Chart
        title="Items by category"
        series={[
          {
            type: "bar",
            x: d.groups.map((g: Row) => g.category),
            y: d.groups.map((g: Row) => g.Items),
          },
        ]}
      />
      <div className="bar">
        <input
          placeholder="Search order ID"
          aria-label="Search order ID"
          value={q}
          onChange={(e) => {
            search(e.target.value);
            go(0);
          }}
        />
        <a
          download={
            report.synthetic
              ? "ReturnLens-synthetic-groups.csv"
              : "ReturnLens-groups.csv"
          }
          href={"data:text/csv;charset=utf-8," + encodeURIComponent(csv)}
        >
          <Download size={16} />
          Group CSV
        </a>
      </div>
      {value ? (
        <>
          <Table
            rows={value.rows}
            sort={(k) => {
              order(k);
              reverse(k === sort ? !desc : true);
              go(0);
            }}
          />
          <div className="bar">
            <button disabled={!page} onClick={() => go(page - 1)}>
              Previous
            </button>
            Page {page + 1} · {value.count} matches
            <button
              disabled={(page + 1) * 25 >= value.count}
              onClick={() => go(page + 1)}
            >
              Next
            </button>
          </div>
        </>
      ) : (
        <Status error={error} />
      )}
    </>
  );
}
