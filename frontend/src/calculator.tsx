import { useState } from "react";
import { createRoot } from "react-dom/client";
import { defaults, Financial, Inputs } from "./analytics";
import { Status, useApi, type Row } from "./ui";
import "./style.css";

function Calculator() {
  const [settings, set] = useState(defaults);
  const [payload, submit] = useState<Row>();
  const [invalid, warn] = useState("");
  const { value, error } = useApi(payload ? "scenario" : "", payload);
  return (
    <main>
      <section className="stack" style={{ maxWidth: 1150 }}>
        <div>
          <strong>ReturnLens</strong>
          <h1>Return policy calculator</h1>
          <p>
            Compare current costs with a proposed policy. Use one period and one
            currency. Only enter non-sensitive totals. The server calculates
            results without storing your inputs. This public tool uses your
            assumptions. The historical dashboard and trained model stay
            offline.
          </p>
        </div>
        <form
          className="stack"
          onChange={() => {
            submit(undefined);
            warn("");
          }}
          onSubmit={(event) => {
            event.preventDefault();
            const data = new FormData(event.currentTarget);
            const totals = Object.fromEntries(
              Array.from(data, ([key, v]) => [key, Number(v)]),
            );
            if (
              totals.returned_sales > totals.sales ||
              (!totals.returns && totals.returned_sales)
            ) {
              warn(
                "Returned value must fit within sales and be zero when no items were returned.",
              );
              return;
            }
            submit({ ...totals, ...settings });
          }}
        >
          <article>
            <h2>Period totals</h2>
            <div className="inputs">
              <label>
                Orders
                <input
                  name="orders"
                  type="number"
                  required
                  min="1"
                  max="1000000000"
                />
              </label>
              <label>
                Sales before returns
                <input
                  name="sales"
                  type="number"
                  required
                  min="0.01"
                  max="1000000000000"
                  step="0.01"
                />
              </label>
              <label>
                Returned items
                <input
                  name="returns"
                  type="number"
                  required
                  min="0"
                  max="10000000000"
                />
              </label>
              <label>
                Returned value
                <input
                  name="returned_sales"
                  type="number"
                  required
                  min="0"
                  max="1000000000000"
                  step="0.01"
                />
              </label>
            </div>
          </article>
          <Inputs
            settings={settings}
            set={(next) => {
              set(next);
              submit(undefined);
            }}
            policy
          />
          <button className="primary">Compare policies</button>
          {invalid && <p role="alert">{invalid}</p>}
        </form>
        {payload &&
          (value ? (
            <>
              <h2>Current costs</h2>
              <Financial d={value} policy={false} aggregate />
              <h2>Proposed policy</h2>
              <Financial d={value} policy aggregate />
            </>
          ) : (
            <Status error={error} />
          ))}
        <a href="/assets/licenses.md">Third-party licenses</a>
      </section>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Calculator />);
