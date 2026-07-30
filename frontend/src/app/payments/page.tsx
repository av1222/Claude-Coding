"use client";

import { useEffect, useState, FormEvent } from "react";
import { useAuth } from "@/lib/auth-context";
import { NavBar } from "@/components/NavBar";
import {
  Party,
  BankAccount,
  Payment,
  AgingRow,
  PartyBalanceRow,
  fetchParties,
  fetchBankAccounts,
  createBankAccount,
  fetchPayments,
  createPayment,
  fetchAgingReport,
  fetchPartyBalances,
  ApiError,
} from "@/lib/api";

export default function PaymentsPage() {
  const { user, loading: authLoading } = useAuth();
  const [payments, setPayments] = useState<Payment[]>([]);
  const [parties, setParties] = useState<Party[]>([]);
  const [banks, setBanks] = useState<BankAccount[]>([]);
  const [outstanding, setOutstanding] = useState<AgingRow[]>([]);
  const [balances, setBalances] = useState<PartyBalanceRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [direction, setDirection] = useState<"in" | "out">("in");
  const [party, setParty] = useState<number | "">("");
  const [bankAccount, setBankAccount] = useState<number | "">("");
  const [amount, setAmount] = useState("");
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [reference, setReference] = useState("");
  const [allocateTo, setAllocateTo] = useState<number | "">("");

  const [bankName, setBankName] = useState("");
  const [bankAccountNumber, setBankAccountNumber] = useState("");
  const [bankBankName, setBankBankName] = useState("");
  const [bankError, setBankError] = useState<string | null>(null);

  function load() {
    setLoading(true);
    Promise.all([fetchPayments(), fetchParties(), fetchBankAccounts(), fetchPartyBalances()])
      .then(([pay, p, b, bal]) => {
        setPayments(pay);
        setParties(p);
        setBanks(b);
        setBalances(bal.rows);
      })
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    if (user) load();
  }, [user]);

  useEffect(() => {
    fetchAgingReport(direction === "in" ? "receivable" : "payable").then((r) =>
      setOutstanding(r.rows.filter((row) => (party ? row.party === parties.find((p) => p.id === party)?.name : true)))
    );
  }, [direction, party, parties]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!party || !bankAccount) return;
    try {
      await createPayment({
        direction,
        party,
        bank_account: bankAccount,
        amount,
        date,
        reference,
        allocations: allocateTo
          ? [
              {
                target_type: direction === "in" ? "salesinvoice" : "purchasebill",
                target_id: allocateTo,
                amount,
              },
            ]
          : [],
      });
      setAmount("");
      setReference("");
      setAllocateTo("");
      load();
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : "Failed to post payment");
    }
  }

  async function handleAddBank(e: FormEvent) {
    e.preventDefault();
    setBankError(null);
    try {
      await createBankAccount({
        name: bankName,
        account_number: bankAccountNumber,
        bank_name: bankBankName,
      });
      setBankName("");
      setBankAccountNumber("");
      setBankBankName("");
      load();
    } catch (err) {
      setBankError(err instanceof ApiError ? JSON.stringify(err.body) : "Failed to add bank account");
    }
  }

  if (authLoading || !user) return <div className="p-8 text-neutral-500">Loading...</div>;

  const selectedBalance = balances.find((b) => b.party_id === party);

  return (
    <div className="min-h-screen bg-neutral-950">
      <NavBar />
      <main className="grid grid-cols-1 gap-6 p-6 lg:grid-cols-3">
        <div className="space-y-6">
          <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
            <h2 className="mb-3 font-medium text-neutral-100">Payments</h2>
            {loading ? (
              <p className="text-sm text-neutral-500">Loading...</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-neutral-800 text-left text-neutral-500">
                    <th className="py-1">Date</th>
                    <th className="py-1">Dir</th>
                    <th className="py-1">Party</th>
                    <th className="py-1 text-right">Amount</th>
                    <th className="py-1">Ref</th>
                  </tr>
                </thead>
                <tbody>
                  {payments.map((p) => (
                    <tr key={p.id} className="border-b border-neutral-900">
                      <td className="py-1">{p.date}</td>
                      <td className="py-1 uppercase">{p.direction}</td>
                      <td className="py-1">{p.party_name}</td>
                      <td className="py-1 text-right font-mono">{p.amount}</td>
                      <td className="py-1">{p.reference}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
            <h2 className="mb-3 font-medium text-neutral-100">Bank / Cash Accounts</h2>
            {bankError && <div className="mb-3 rounded bg-red-950 px-3 py-2 text-sm text-red-400">{bankError}</div>}
            <table className="mb-4 w-full text-sm">
              <thead>
                <tr className="border-b border-neutral-800 text-left text-neutral-500">
                  <th className="py-1">Name</th>
                  <th className="py-1">Bank</th>
                  <th className="py-1">Account #</th>
                </tr>
              </thead>
              <tbody>
                {banks.map((b) => (
                  <tr key={b.id} className="border-b border-neutral-900">
                    <td className="py-1">{b.name}</td>
                    <td className="py-1">{b.bank_name}</td>
                    <td className="py-1">{b.account_number}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <form onSubmit={handleAddBank} className="grid grid-cols-3 gap-2">
              <input
                className="rounded border border-neutral-700 px-2 py-1.5 text-sm"
                placeholder="Name (e.g. HDFC Current A/C)"
                value={bankName}
                onChange={(e) => setBankName(e.target.value)}
                required
              />
              <input
                className="rounded border border-neutral-700 px-2 py-1.5 text-sm"
                placeholder="Bank name"
                value={bankBankName}
                onChange={(e) => setBankBankName(e.target.value)}
              />
              <input
                className="rounded border border-neutral-700 px-2 py-1.5 text-sm"
                placeholder="Account number"
                value={bankAccountNumber}
                onChange={(e) => setBankAccountNumber(e.target.value)}
              />
              <button
                type="submit"
                className="col-span-3 rounded bg-neon px-4 py-2 text-sm font-medium text-black"
              >
                Add Bank/Cash Account
              </button>
            </form>
          </section>
        </div>

        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
          <h2 className="mb-3 font-medium text-neutral-100">Record Payment</h2>
          {error && <div className="mb-3 rounded bg-red-950 px-3 py-2 text-sm text-red-400">{error}</div>}
          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Direction</span>
                <select
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={direction}
                  onChange={(e) => setDirection(e.target.value as "in" | "out")}
                >
                  <option value="in">Receipt (in) — from customer</option>
                  <option value="out">Payment (out) — to vendor</option>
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
            <label className="block text-sm">
              <span className="mb-1 block text-neutral-400">Party</span>
              <select
                className="w-full rounded border border-neutral-700 px-3 py-2"
                value={party}
                onChange={(e) => setParty(Number(e.target.value))}
                required
              >
                <option value="">Select party</option>
                {parties.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
              {selectedBalance && (
                <span className="mt-1 block text-xs text-neutral-500">
                  Receivable: <span className="font-mono">{selectedBalance.receivable}</span> · Payable:{" "}
                  <span className="font-mono">{selectedBalance.payable}</span>
                </span>
              )}
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-neutral-400">Bank / cash account</span>
              <select
                className="w-full rounded border border-neutral-700 px-3 py-2"
                value={bankAccount}
                onChange={(e) => setBankAccount(Number(e.target.value))}
                required
              >
                <option value="">Select account</option>
                {banks.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-neutral-400">Amount</span>
              <input
                className="w-full rounded border border-neutral-700 px-3 py-2"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                required
              />
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-neutral-400">Reference (UTR / cheque no.)</span>
              <input
                className="w-full rounded border border-neutral-700 px-3 py-2"
                value={reference}
                onChange={(e) => setReference(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-neutral-400">
                Allocate against ({direction === "in" ? "invoice" : "bill"}) — optional, leave blank for
                on-account advance
              </span>
              <select
                className="w-full rounded border border-neutral-700 px-3 py-2"
                value={allocateTo}
                onChange={(e) => setAllocateTo(Number(e.target.value))}
              >
                <option value="">None (on-account)</option>
                {outstanding.map((row) => (
                  <option key={row.id} value={row.id}>
                    {row.number} — outstanding {row.outstanding}
                  </option>
                ))}
              </select>
            </label>
            <button type="submit" className="rounded bg-neon px-4 py-2 text-sm font-medium text-black">
              Record Payment
            </button>
          </form>
        </section>

        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
          <h2 className="mb-3 font-medium text-neutral-100">Party Balances</h2>
          <p className="mb-3 text-xs text-neutral-500">
            Total receivable:{" "}
            <span className="font-mono text-neutral-300">
              {balances.reduce((s, b) => s + Number(b.receivable), 0).toFixed(2)}
            </span>{" "}
            · Total payable:{" "}
            <span className="font-mono text-neutral-300">
              {balances.reduce((s, b) => s + Number(b.payable), 0).toFixed(2)}
            </span>
          </p>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-neutral-800 text-left text-neutral-500">
                <th className="py-1">Party</th>
                <th className="py-1 text-right">Receivable</th>
                <th className="py-1 text-right">Payable</th>
              </tr>
            </thead>
            <tbody>
              {balances.map((b) => (
                <tr key={b.party_id} className="border-b border-neutral-900">
                  <td className="py-1">{b.name}</td>
                  <td className="py-1 text-right font-mono">
                    {Number(b.receivable) !== 0 ? b.receivable : ""}
                  </td>
                  <td className="py-1 text-right font-mono">{Number(b.payable) !== 0 ? b.payable : ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      </main>
    </div>
  );
}
