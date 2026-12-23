import { createRoot } from "react-dom/client";
import { useEffect, useState } from "react";
import {
  PanelLeft,
  LayoutDashboard,
  ScanLine,
  UsersRound,
  Wallet,
  SlidersHorizontal,
  ChartNoAxesCombined,
  Database,
  Layers,
  Boxes,
  Contact,
  Target,
  Upload,
  FlaskConical,
  Moon,
  Printer,
} from "lucide-react";
import { Status, useApi, type Row } from "./ui";
import { Financial, Inputs, defaults, Explorer } from "./analytics";
import { Predictor, Review, Performance } from "./models";
import "./style.css";
import { Intelligence, Lab, Optimizer } from "./intelligence";
import { Batch } from "./batch";

const names = [
  "Executive overview",
  "Risk predictor",
  "Pattern review",
  "Financial losses",
  "Policy simulator",
  "Model performance",
  "Data explorer",
  "Customer intelligence",
  "Product intelligence",
  "Impact optimizer",
  "Bulk predictions",
  "Model lab",
];
const icons = [
  LayoutDashboard,
  ScanLine,
  UsersRound,
  Wallet,
  SlidersHorizontal,
  ChartNoAxesCombined,
  Database,
  Contact,
  Boxes,
  Target,
  Upload,
  FlaskConical,
];
function Dashboard({ r }: { r: Row }) {
  const [page, move] = useState(0),
    [collapsed, toggle] = useState(innerWidth <= 900);
  useEffect(() => {
    const media = matchMedia("(max-width: 900px)");
    const sync = () => toggle(media.matches);
    media.addEventListener("change", sync);
    return () => media.removeEventListener("change", sync);
  }, []);
  useEffect(() => {
    if (r.synthetic) document.title = "ReturnLens | Synthetic demo";
  }, [r.synthetic]);
  const [min, max] = r.splits[2];
  const [start, from] = useState(min),
    [end, to] = useState(max),
    [category, group] = useState("");
  const [settings, set] = useState(defaults);
  const query = new URLSearchParams({ start, end, category }).toString();
  const { value: d, error } = useApi(
    [3, 4, 6].includes(page) ? "summary?" + query : "",
    settings,
  );
  const filtered = [0, 3, 4, 6, 7, 8, 9].includes(page);
  const [dark, theme] = useState(
    localStorage.getItem("ReturnLens.theme") === "dark",
  );
  return (
    <div className={"app" + (collapsed ? " mini" : "") + (dark ? " dark" : "")}>
      <aside>
        <div className="logo">
          <svg
            width="37"
            height="37"
            viewBox="0 0 40 40"
            fill="none"
            stroke="#50dfc8"
            strokeWidth="3.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M6 14A15 15 0 1 1 6 26M5 5v10h10" />
            <path stroke="white" d="M14 26v-4m6 4v-9m6 9V13" />
          </svg>
          <span>ReturnLens</span>
        </div>
        <nav>
          {names.map((n, i) => {
            const Icon = icons[i];
            return (
              <div key={n}>
                {i === 7 && <small>Analysis & scoring</small>}
                {[0, 3, 5].includes(i) && (
                  <small>
                    {i === 0
                      ? "Intelligence"
                      : i === 3
                        ? "Optimization"
                        : "Workspace"}
                  </small>
                )}
                <button
                  title={n}
                  aria-current={page === i ? "page" : undefined}
                  onClick={() => {
                    move(i);
                    if (innerWidth <= 900) toggle(true);
                    scrollTo(0, 0);
                  }}
                >
                  <Icon size={19} />
                  <span>{n}</span>
                </button>
              </div>
            );
          })}
        </nav>
        <footer>
          <Layers size={18} />
          <span>
            {r.synthetic ? "Synthetic demo" : "DMC 2016"}
            <br />
            Fashion retail
          </span>
        </footer>
      </aside>
      <main>
        <header>
          <button
            aria-label="Toggle navigation"
            aria-expanded={!collapsed}
            onClick={() => toggle(!collapsed)}
          >
            <PanelLeft size={20} />
          </button>
          <span>E-Commerce Return Risk &amp; Loss Optimization</span>
          <button
            aria-label="Toggle theme"
            aria-pressed={dark}
            onClick={() => {
              theme(!dark);
              localStorage.setItem("ReturnLens.theme", dark ? "light" : "dark");
            }}
          >
            <Moon size={18} />
          </button>
          <button
            aria-label="Print or save PDF"
            title="Print or save PDF"
            onClick={() => window.print()}
          >
            <Printer size={18} />
          </button>
          <b>{r.best}</b>
        </header>
        {r.synthetic && (
          <div className="demo-banner">
            <b>Synthetic demo</b>
            <span>
              Fictional orders, customers and outcomes. Model scores and savings
              illustrate this simulation only.
            </span>
            <a href="/assets/licenses.md">Licenses</a>
          </div>
        )}
        <section key={page} className="stack">
          <div className="bar">
            <h1>{names[page]}</h1>
            {filtered && (
              <div className="filters">
                <input
                  aria-label="Start date"
                  type="date"
                  min={min}
                  max={end}
                  value={start}
                  onChange={(e) => from(e.target.value || min)}
                />
                –
                <input
                  aria-label="End date"
                  type="date"
                  min={start}
                  max={max}
                  value={end}
                  onChange={(e) => to(e.target.value || max)}
                />
                <select
                  aria-label="Product group"
                  value={category}
                  onChange={(e) => group(e.target.value)}
                >
                  <option value="">All groups</option>
                  {r.groups.map((g: string) => (
                    <option key={g}>{g}</option>
                  ))}
                </select>
              </div>
            )}
          </div>
          {filtered && (
            <div className="bar">
              <small>
                Basket items | {start} to {end} |{" "}
                {r.synthetic ? "Synthetic demo" : "DMC 2016"}
              </small>
            </div>
          )}
          {(page === 3 || page === 4) && (
            <Inputs settings={settings} set={set} policy={page === 4} />
          )}
          {page === 0 ? (
            <Intelligence key={query} query={query} customer={false} home />
          ) : page === 11 ? (
            <Lab />
          ) : page === 10 ? (
            <Batch />
          ) : page === 9 ? (
            <Optimizer query={query} />
          ) : page >= 7 ? (
            <Intelligence
              key={query + page}
              query={query}
              customer={page === 7}
            />
          ) : page === 1 ? (
            <Predictor r={r} />
          ) : page === 2 ? (
            <Review r={r} />
          ) : page === 5 ? (
            <Performance r={r} />
          ) : !d ? (
            <Status error={error} />
          ) : !d.count ? (
            <article>
              No orders in this selection. Expand the dates or choose all
              groups.
            </article>
          ) : page === 6 ? (
            <Explorer key={query} query={query} d={d} report={r} />
          ) : (
            <Financial d={d} policy={page === 4} />
          )}
        </section>
      </main>
    </div>
  );
}
function App() {
  const { value, error } = useApi("report");
  if (value && import.meta.env.MODE === "demo" && !value.synthetic)
    return <Status error="Synthetic data required." />;
  return value ? <Dashboard r={value} /> : <Status error={error} />;
}
createRoot(document.getElementById("root")!).render(<App />);
