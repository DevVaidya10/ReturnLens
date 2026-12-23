import { useState, useEffect, useRef } from "react";
import Plotly from "plotly.js-basic-dist-min";
import { ArrowUpDown, Activity } from "lucide-react";

export type Row = Record<string, any>;
export const pct = (v: number) => (100 * v).toFixed(1) + "%";
export const fmt = (v: number) => Math.round(v).toLocaleString("en-US");
export function useApi(url: string, body?: Row) {
  const [state, set] = useState<{ value?: Row; error?: string }>({});
  const json = JSON.stringify(body);
  useEffect(() => {
    if (!url) return;
    const abort = new AbortController();
    set({});
    const id = setTimeout(async () => {
      try {
        const r = await fetch("/api/" + url, {
          signal: abort.signal,
          method: json ? "POST" : "GET",
          body: json,
          headers: { "Content-Type": "application/json" },
        });
        if (!r.ok)
          throw Error(
            r.status === 422
              ? "Check input ranges and selections."
              : "Request failed. Check the local API.",
          );
        set({ value: await r.json() });
      } catch (e) {
        if (!abort.signal.aborted) set({ error: String(e) });
      }
    }, 130);
    return () => {
      abort.abort();
      clearTimeout(id);
    };
  }, [url, json]);
  return state;
}
export function Chart({
  title,
  series,
  percent = false,
  horizontal = false,
}: {
  title: string;
  series: Row[];
  percent?: boolean;
  horizontal?: boolean;
}) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current!;
    const axis = {
      gridcolor: "#edf1f6",
      zerolinecolor: "#ccd6e3",
      tickformat: percent ? ".0%" : undefined,
    };
    Plotly.react(
      el,
      series as Plotly.Data[],
      {
        autosize: true,
        margin: { l: 64, r: 18, t: 15, b: 58 },
        colorway: ["#008c80", "#6464d9", "#da8345", "#4271ac"],
        font: { family: "Segoe UI", color: "#526580", size: 12 },
        legend: { orientation: "h", y: -0.18 },
        hovermode: "closest",
        xaxis: horizontal ? axis : { showgrid: false, automargin: true },
        yaxis: horizontal ? { automargin: true } : axis,
      },
      { displayModeBar: false, responsive: false },
    );
    const ro = new ResizeObserver(() => {
      if (el.isConnected && el.offsetWidth)
        void Promise.resolve(Plotly.Plots.resize(el)).catch((err) => {
          if (el.isConnected && el.offsetWidth) throw err;
        });
    });
    ro.observe(el);
    return () => {
      ro.disconnect();
      Plotly.purge(el);
    };
  }, [series, percent, horizontal]);
  return (
    <article>
      <h2>{title}</h2>
      <div className="chart" ref={ref} />
    </article>
  );
}
function NumberView({ value, rate }: { value: number; rate: boolean }) {
  const [n, set] = useState(0);
  useEffect(() => {
    const start = performance.now();
    let id = 0;
    function tick() {
      const t = matchMedia("(prefers-reduced-motion: reduce)").matches
        ? 1
        : Math.min(1, (performance.now() - start) / 450);
      set(value * (1 - (1 - t) ** 3));
      if (t < 1) id = requestAnimationFrame(tick);
    }
    tick();
    return () => cancelAnimationFrame(id);
  }, [value]);
  return (
    <strong>
      <span className="screen-value">{rate ? pct(n) : fmt(n)}</span>
      <span className="print-value">{rate ? pct(value) : fmt(value)}</span>
    </strong>
  );
}
export function Cards({ items }: { items: [string, number, string, any?][] }) {
  return (
    <div className="cards">
      {items.map(([label, v, caption, Icon = Activity]) => (
        <article key={label}>
          <div className="flex items-center justify-between">
            {label}
            <i>
              <Icon size={18} />
            </i>
          </div>
          <NumberView value={v} rate={label.endsWith("%")} />
          <small>{caption}</small>
        </article>
      ))}
    </div>
  );
}
export function Table({
  rows,
  sort,
}: {
  rows: Row[];
  sort?: (key: string) => void;
}) {
  if (!rows.length) return <article>No matching records</article>;
  return (
    <article className="scroll">
      <table>
        <thead>
          <tr>
            {Object.keys(rows[0]).map((k) => (
              <th key={k}>
                {sort ? (
                  <button onClick={() => sort(k)}>
                    {k}
                    <ArrowUpDown size={13} />
                  </button>
                ) : (
                  k
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {Object.values(r).map((v, j) => (
                <td key={j}>
                  {typeof v === "number" && !Number.isInteger(v)
                    ? v.toFixed(3)
                    : v}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </article>
  );
}
export function Status({ error }: { error?: string }) {
  return (
    <article role="status">
      {error || "Loading ReturnLens…"}
      {error && <button onClick={() => location.reload()}>Reload</button>}
    </article>
  );
}
