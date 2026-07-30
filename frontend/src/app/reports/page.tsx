"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { NavBar } from "@/components/NavBar";
import {
  StockValuation,
  AgingReport,
  ProfitAndLoss,
  BalanceSheet,
  PartyBalances,
  fetchStockValuation,
  fetchAgingReport,
  fetchProfitAndLoss,
  fetchBalanceSheet,
  fetchPartyBalances,
} from "@/lib/api";

export default function ReportsPage() {
  const { user, loading: authLoading } = useAuth();
  const [valuation, setValuation] = useState<StockValuation | null>(null);
  const [receivables, setReceivables] = useState<AgingReport | null>(null);
  const [payables, setPayables] = useState<AgingReport | null>(null);
  const [pl, setPl] = useState<ProfitAndLoss | null>(null);
  const [bs, setBs] = useState<BalanceSheet | null>(null);
  const [partyBalances, setPartyBalances] = useState<PartyBalances | null>(null);

  useEffect(() => {
    if (!user) return;
    fetchStockValuation().then(setValuation);
    fetchAgingReport("receivable").then(setReceivables);
    fetchAgingReport("payable").then(setPayables);
    fetchProfitAndLoss("2000-01-01", new Date().toISOString().slice(0, 10)).then(setPl);
    fetchBalanceSheet().then(setBs);
    fetchPartyBalances().then(setPartyBalances);
  }, [user]);

  if (authLoading || !user) return <div className="p-8 text-neutral-500">Loading...</div>;

  return (
    <div className="min-h-screen bg-neutral-950">
      <NavBar />
      <main className="grid grid-cols-1 gap-6 p-6 lg:grid-cols-2">
        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
          <h2 className="mb-3 font-medium text-neutral-100">Profit &amp; Loss (all-time to today)</h2>
          {!pl ? (
            <p className="text-sm text-neutral-500">Loading...</p>
          ) : (
            <>
              <p className="mb-1 text-xs font-semibold uppercase text-neutral-500">Income</p>
              {pl.income.map((row) => (
                <div key={row.code} className="flex justify-between text-sm">
                  <span>{row.name}</span>
                  <span className="font-mono">{row.amount}</span>
                </div>
              ))}
              <div className="mb-2 flex justify-between border-t border-neutral-800 pt-1 text-sm font-medium">
                <span>Total income</span>
                <span className="font-mono">{pl.income_total}</span>
              </div>
              <p className="mb-1 text-xs font-semibold uppercase text-neutral-500">Expenses</p>
              {pl.expenses.map((row) => (
                <div key={row.code} className="flex justify-between text-sm">
                  <span>{row.name}</span>
                  <span className="font-mono">{row.amount}</span>
                </div>
              ))}
              <div className="mb-2 flex justify-between border-t border-neutral-800 pt-1 text-sm font-medium">
                <span>Total expenses</span>
                <span className="font-mono">{pl.expense_total}</span>
              </div>
              <div className="flex justify-between border-t border-neutral-700 pt-2 text-sm font-semibold">
                <span>Net profit</span>
                <span className="font-mono">{pl.net_profit}</span>
              </div>
            </>
          )}
        </section>

        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
          <h2 className="mb-3 font-medium text-neutral-100">
            Balance Sheet (as of {bs?.as_of ?? "..."})
            {bs && (
              <span
                className={`ml-2 rounded px-2 py-0.5 text-xs ${
                  bs.balanced ? "bg-neon/15 text-neon" : "bg-red-950 text-red-400"
                }`}
              >
                {bs.balanced ? "Balanced" : "NOT balanced"}
              </span>
            )}
          </h2>
          {!bs ? (
            <p className="text-sm text-neutral-500">Loading...</p>
          ) : (
            <>
              <p className="mb-1 text-xs font-semibold uppercase text-neutral-500">Assets</p>
              {bs.assets.map((row) => (
                <div key={row.code} className="flex justify-between text-sm">
                  <span>{row.name}</span>
                  <span className="font-mono">{row.amount}</span>
                </div>
              ))}
              <div className="mb-2 flex justify-between border-t border-neutral-800 pt-1 text-sm font-medium">
                <span>Total assets</span>
                <span className="font-mono">{bs.assets_total}</span>
              </div>
              <p className="mb-1 text-xs font-semibold uppercase text-neutral-500">Liabilities</p>
              {bs.liabilities.map((row) => (
                <div key={row.code} className="flex justify-between text-sm">
                  <span>{row.name}</span>
                  <span className="font-mono">{row.amount}</span>
                </div>
              ))}
              <div className="mb-2 flex justify-between border-t border-neutral-800 pt-1 text-sm">
                <span>Total liabilities</span>
                <span className="font-mono">{bs.liabilities_total}</span>
              </div>
              <p className="mb-1 text-xs font-semibold uppercase text-neutral-500">Equity</p>
              {bs.equity.map((row) => (
                <div key={row.code} className="flex justify-between text-sm">
                  <span>{row.name}</span>
                  <span className="font-mono">{row.amount}</span>
                </div>
              ))}
              <div className="flex justify-between text-sm">
                <span>Retained earnings</span>
                <span className="font-mono">{bs.retained_earnings}</span>
              </div>
              <div className="flex justify-between border-t border-neutral-700 pt-2 text-sm font-semibold">
                <span>Total liabilities + equity</span>
                <span className="font-mono">{bs.total_liabilities_and_equity}</span>
              </div>
            </>
          )}
        </section>

        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4 lg:col-span-2">
          <h2 className="mb-3 font-medium text-neutral-100">Stock Valuation</h2>
          {!valuation ? (
            <p className="text-sm text-neutral-500">Loading...</p>
          ) : (
            <>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-neutral-800 text-left text-neutral-500">
                    <th className="py-1">Name</th>
                    <th className="py-1 text-right">Qty</th>
                    <th className="py-1 text-right">Price</th>
                    <th className="py-1 text-right">Avg cost</th>
                    <th className="py-1 text-right">Value</th>
                  </tr>
                </thead>
                <tbody>
                  {valuation.items.map((item) => (
                    <tr key={item.id} className="border-b border-neutral-900">
                      <td className="py-1">{item.name}</td>
                      <td className="py-1 text-right font-mono">{item.qty_on_hand}</td>
                      <td className="py-1 text-right font-mono">{item.selling_price}</td>
                      <td className="py-1 text-right font-mono">{item.avg_cost}</td>
                      <td className="py-1 text-right font-mono">{item.value}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mt-3 text-sm font-medium text-neutral-300">
                Total stock value: <span className="font-mono">{valuation.total_value}</span>
              </p>
            </>
          )}
        </section>

        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4 lg:col-span-2">
          <h2 className="mb-1 font-medium text-neutral-100">Payables &amp; Receivables — Current Balances</h2>
          <p className="mb-3 text-xs text-neutral-500">
            Every party&apos;s true current balance straight from the ledger — includes opening balances and
            journal entries, not just invoices/bills (see the age-bucketed sections below for that).
          </p>
          {!partyBalances ? (
            <p className="text-sm text-neutral-500">Loading...</p>
          ) : (
            <>
              <div className="mb-3 grid grid-cols-2 gap-2 text-sm">
                <div className="rounded border border-neutral-800 p-2 text-center">
                  <div className="text-xs text-neutral-500">Total receivable</div>
                  <div className="font-mono text-neutral-200">{partyBalances.total_receivable}</div>
                </div>
                <div className="rounded border border-neutral-800 p-2 text-center">
                  <div className="text-xs text-neutral-500">Total payable</div>
                  <div className="font-mono text-neutral-200">{partyBalances.total_payable}</div>
                </div>
              </div>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-neutral-800 text-left text-neutral-500">
                    <th className="py-1">Party</th>
                    <th className="py-1">Type</th>
                    <th className="py-1 text-right">Receivable</th>
                    <th className="py-1 text-right">Payable</th>
                  </tr>
                </thead>
                <tbody>
                  {partyBalances.rows.map((row) => (
                    <tr key={row.party_id} className="border-b border-neutral-900">
                      <td className="py-1">{row.name}</td>
                      <td className="py-1 capitalize">{row.party_type}</td>
                      <td className="py-1 text-right font-mono">
                        {Number(row.receivable) !== 0 ? row.receivable : ""}
                      </td>
                      <td className="py-1 text-right font-mono">
                        {Number(row.payable) !== 0 ? row.payable : ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </section>

        <AgingSection title="Receivables aging (by invoice)" report={receivables} />
        <AgingSection title="Payables aging (by bill)" report={payables} />
      </main>
    </div>
  );
}

function AgingSection({ title, report }: { title: string; report: AgingReport | null }) {
  return (
    <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
      <h2 className="mb-3 font-medium text-neutral-100">{title}</h2>
      {!report ? (
        <p className="text-sm text-neutral-500">Loading...</p>
      ) : (
        <>
          <div className="mb-3 grid grid-cols-4 gap-2 text-xs">
            {Object.entries(report.buckets).map(([bucket, amount]) => (
              <div key={bucket} className="rounded border border-neutral-800 p-2 text-center">
                <div className="text-neutral-500">{bucket}d</div>
                <div className="font-mono text-neutral-200">{amount}</div>
              </div>
            ))}
          </div>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-neutral-800 text-left text-neutral-500">
                <th className="py-1">#</th>
                <th className="py-1">Party</th>
                <th className="py-1 text-right">Outstanding</th>
                <th className="py-1 text-right">Age (days)</th>
              </tr>
            </thead>
            <tbody>
              {report.rows.map((row) => (
                <tr key={row.id} className="border-b border-neutral-900">
                  <td className="py-1">{row.number}</td>
                  <td className="py-1">{row.party}</td>
                  <td className="py-1 text-right font-mono">{row.outstanding}</td>
                  <td className="py-1 text-right font-mono">{row.age_days}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p className="mt-3 text-sm font-medium text-neutral-300">
            Total outstanding: <span className="font-mono">{report.total_outstanding}</span>
          </p>
        </>
      )}
    </section>
  );
}
