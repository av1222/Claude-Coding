"use client";

import { useEffect, useState, FormEvent } from "react";
import { useAuth } from "@/lib/auth-context";
import { NavBar } from "@/components/NavBar";
import {
  Party,
  InventoryItem,
  SalesInvoice,
  SalesInvoiceLineInput,
  fetchParties,
  fetchInventoryItems,
  fetchSalesInvoices,
  createSalesInvoice,
  ApiError,
} from "@/lib/api";

const emptyLine: SalesInvoiceLineInput = { item: 0, qty: "", unit_price: "", tax_rate: "0" };

export default function SalesPage() {
  const { user, loading: authLoading } = useAuth();
  const [invoices, setInvoices] = useState<SalesInvoice[]>([]);
  const [customers, setCustomers] = useState<Party[]>([]);
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [customer, setCustomer] = useState<number | "">("");
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [lines, setLines] = useState<SalesInvoiceLineInput[]>([{ ...emptyLine }]);

  function load() {
    setLoading(true);
    Promise.all([fetchSalesInvoices(), fetchParties(), fetchInventoryItems()])
      .then(([inv, p, i]) => {
        setInvoices(inv);
        setCustomers(p.filter((party) => party.party_type !== "vendor"));
        setItems(i);
      })
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    if (user) load();
  }, [user]);

  function updateLine(idx: number, patch: Partial<SalesInvoiceLineInput>) {
    setLines((prev) => prev.map((l, i) => (i === idx ? { ...l, ...patch } : l)));
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!customer) return;
    try {
      await createSalesInvoice({
        customer,
        date,
        lines: lines.filter((l) => l.item && l.qty && l.unit_price),
      });
      setLines([{ ...emptyLine }]);
      load();
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : "Failed to post invoice");
    }
  }

  if (authLoading || !user) return <div className="p-8 text-neutral-500">Loading...</div>;

  return (
    <div className="min-h-screen bg-neutral-950">
      <NavBar />
      <main className="grid grid-cols-1 gap-6 p-6 lg:grid-cols-2">
        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
          <h2 className="mb-3 font-medium text-neutral-100">Sales Invoices</h2>
          {loading ? (
            <p className="text-sm text-neutral-500">Loading...</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-neutral-800 text-left text-neutral-500">
                  <th className="py-1">Invoice #</th>
                  <th className="py-1">Date</th>
                  <th className="py-1">Customer</th>
                  <th className="py-1 text-right">Total</th>
                  <th className="py-1 text-right">COGS</th>
                </tr>
              </thead>
              <tbody>
                {invoices.map((inv) => (
                  <tr key={inv.id} className="border-b border-neutral-900">
                    <td className="py-1">{inv.invoice_number}</td>
                    <td className="py-1">{inv.date}</td>
                    <td className="py-1">{inv.customer_name}</td>
                    <td className="py-1 text-right font-mono">{inv.total_amount}</td>
                    <td className="py-1 text-right font-mono">{inv.cogs_amount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
          <h2 className="mb-3 font-medium text-neutral-100">Create Sales Invoice</h2>
          {error && <div className="mb-3 rounded bg-red-950 px-3 py-2 text-sm text-red-400">{error}</div>}
          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Customer</span>
                <select
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={customer}
                  onChange={(e) => setCustomer(Number(e.target.value))}
                  required
                >
                  <option value="">Select customer</option>
                  {customers.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Date</span>
                <input
                  type="date"
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  required
                />
              </label>
            </div>

            <div className="space-y-2">
              <span className="block text-sm text-neutral-400">Line items</span>
              {lines.map((line, idx) => (
                <div key={idx} className="grid grid-cols-4 gap-2">
                  <select
                    className="col-span-2 rounded border border-neutral-700 px-2 py-1.5 text-sm"
                    value={line.item || ""}
                    onChange={(e) => updateLine(idx, { item: Number(e.target.value) })}
                  >
                    <option value="">Item</option>
                    {items.map((i) => (
                      <option key={i.id} value={i.id}>
                        {i.name} ({i.qty_on_hand} in stock)
                      </option>
                    ))}
                  </select>
                  <input
                    className="rounded border border-neutral-700 px-2 py-1.5 text-sm"
                    placeholder="Qty"
                    value={line.qty}
                    onChange={(e) => updateLine(idx, { qty: e.target.value })}
                  />
                  <input
                    className="rounded border border-neutral-700 px-2 py-1.5 text-sm"
                    placeholder="Unit price"
                    value={line.unit_price}
                    onChange={(e) => updateLine(idx, { unit_price: e.target.value })}
                  />
                  <input
                    className="col-span-4 rounded border border-neutral-700 px-2 py-1.5 text-sm"
                    placeholder="Tax rate % (e.g. 18)"
                    value={line.tax_rate}
                    onChange={(e) => updateLine(idx, { tax_rate: e.target.value })}
                  />
                </div>
              ))}
              <button
                type="button"
                onClick={() => setLines((prev) => [...prev, { ...emptyLine }])}
                className="text-sm text-neutral-400 underline"
              >
                + Add line
              </button>
            </div>

            <button type="submit" className="rounded bg-neon px-4 py-2 text-sm font-medium text-black">
              Post Invoice
            </button>
          </form>
        </section>
      </main>
    </div>
  );
}
