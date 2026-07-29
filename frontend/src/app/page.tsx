"use client";

import { useEffect, useState, FormEvent } from "react";
import { useAuth } from "@/lib/auth-context";
import {
  Account,
  LedgerStatement,
  JournalLineInput,
  fetchAccounts,
  fetchLedgerStatement,
  postJournalEntry,
  ApiError,
} from "@/lib/api";
import { NavBar } from "@/components/NavBar";

const emptyLine: JournalLineInput = { account: 0, debit: "0", credit: "0", description: "" };

function AccountTree({
  accounts,
  parentId,
  depth,
  expanded,
  toggle,
  selected,
  onSelect,
}: {
  accounts: Account[];
  parentId: number | null;
  depth: number;
  expanded: Set<number>;
  toggle: (id: number) => void;
  selected: Account | null;
  onSelect: (account: Account) => void;
}) {
  const children = accounts.filter((a) => a.parent === parentId);
  if (children.length === 0) return null;

  return (
    <ul className={depth === 0 ? "" : "border-l border-slate-100 pl-3"}>
      {children.map((account) => {
        const hasChildren = accounts.some((a) => a.parent === account.id);
        const isOpen = expanded.has(account.id);
        return (
          <li key={account.id}>
            <button
              onClick={() => (hasChildren ? toggle(account.id) : onSelect(account))}
              disabled={account.is_group && !hasChildren}
              className={`flex w-full items-center justify-between rounded px-2 py-1.5 text-left text-sm ${
                hasChildren ? "font-semibold text-slate-700" : "text-slate-800 hover:bg-slate-50"
              } ${selected?.id === account.id ? "bg-slate-100" : ""}`}
            >
              <span className="flex items-center gap-1">
                {hasChildren && <span className="text-xs text-slate-400">{isOpen ? "▾" : "▸"}</span>}
                {account.code} — {account.name}
              </span>
              <span className="text-xs uppercase text-slate-400">{account.type}</span>
            </button>
            {hasChildren && isOpen && (
              <AccountTree
                accounts={accounts}
                parentId={account.id}
                depth={depth + 1}
                expanded={expanded}
                toggle={toggle}
                selected={selected}
                onSelect={onSelect}
              />
            )}
          </li>
        );
      })}
    </ul>
  );
}

export default function Dashboard() {
  const { user, loading: authLoading } = useAuth();
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [selected, setSelected] = useState<Account | null>(null);
  const [statement, setStatement] = useState<LedgerStatement | null>(null);
  const [loadingAccounts, setLoadingAccounts] = useState(true);
  const [expanded, setExpanded] = useState<Set<number>>(new Set());

  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [narration, setNarration] = useState("");
  const [lines, setLines] = useState<JournalLineInput[]>([{ ...emptyLine }, { ...emptyLine }]);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  function load() {
    setLoadingAccounts(true);
    fetchAccounts()
      .then(setAccounts)
      .finally(() => setLoadingAccounts(false));
  }

  useEffect(() => {
    if (user) load();
  }, [user]);

  function toggleExpanded(id: number) {
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  async function selectAccount(account: Account) {
    if (account.is_group) return;
    setSelected(account);
    setStatement(null);
    const stmt = await fetchLedgerStatement(account.id);
    setStatement(stmt);
  }

  function updateLine(idx: number, patch: Partial<JournalLineInput>) {
    setLines((prev) => prev.map((l, i) => (i === idx ? { ...l, ...patch } : l)));
  }

  const totalDebit = lines.reduce((sum, l) => sum + (Number(l.debit) || 0), 0);
  const totalCredit = lines.reduce((sum, l) => sum + (Number(l.credit) || 0), 0);
  const isBalanced = totalDebit === totalCredit && totalDebit > 0;

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    try {
      await postJournalEntry({
        date,
        narration,
        lines: lines.filter((l) => l.account && (Number(l.debit) > 0 || Number(l.credit) > 0)),
      });
      setSuccess("Journal entry posted.");
      setNarration("");
      setLines([{ ...emptyLine }, { ...emptyLine }]);
      load();
      if (selected) selectAccount(selected);
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : "Failed to post entry");
    }
  }

  if (authLoading || !user) {
    return <div className="p-8 text-slate-500">Loading...</div>;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <NavBar />

      <main className="grid grid-cols-1 gap-6 p-6 lg:grid-cols-3">
        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 font-medium text-slate-900">Chart of Accounts — {accounts.length}</h2>
          {loadingAccounts ? (
            <p className="text-sm text-slate-500">Loading accounts...</p>
          ) : (
            <AccountTree
              accounts={accounts}
              parentId={null}
              depth={0}
              expanded={expanded}
              toggle={toggleExpanded}
              selected={selected}
              onSelect={selectAccount}
            />
          )}
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 font-medium text-slate-900">Ledger Statement</h2>
          {!selected && <p className="text-sm text-slate-500">Select a leaf account to view its ledger.</p>}
          {selected && !statement && <p className="text-sm text-slate-500">Loading...</p>}
          {statement && (
            <div>
              <p className="mb-2 text-sm text-slate-600">
                {statement.account.code} — {statement.account.name}
              </p>
              <p className="mb-3 text-sm text-slate-500">
                Opening balance: <span className="font-mono">{statement.opening_balance}</span>
              </p>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-left text-slate-500">
                    <th className="py-1">Date</th>
                    <th className="py-1">Narration</th>
                    <th className="py-1 text-right">Debit</th>
                    <th className="py-1 text-right">Credit</th>
                    <th className="py-1 text-right">Balance</th>
                  </tr>
                </thead>
                <tbody>
                  {statement.lines.map((line, idx) => (
                    <tr key={idx} className="border-b border-slate-50">
                      <td className="py-1">{line.date}</td>
                      <td className="py-1">{line.narration}</td>
                      <td className="py-1 text-right font-mono">{line.debit}</td>
                      <td className="py-1 text-right font-mono">{line.credit}</td>
                      <td className="py-1 text-right font-mono">{line.running_balance}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="mt-3 text-sm font-medium text-slate-700">
                Closing balance: <span className="font-mono">{statement.closing_balance}</span>
              </p>
            </div>
          )}
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 font-medium text-slate-900">New Journal Entry</h2>
          <p className="mb-3 text-xs text-slate-500">
            For things like opening capital, corrections, or anything not covered by Purchases/Sales/Payments.
          </p>
          {error && <div className="mb-3 rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}
          {success && <div className="mb-3 rounded bg-green-50 px-3 py-2 text-sm text-green-700">{success}</div>}
          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="grid grid-cols-2 gap-2">
              <label className="block text-sm">
                <span className="mb-1 block text-slate-600">Date</span>
                <input
                  type="date"
                  className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                  value={date}
                  onChange={(e) => setDate(e.target.value)}
                  required
                />
              </label>
              <label className="block text-sm">
                <span className="mb-1 block text-slate-600">Narration</span>
                <input
                  className="w-full rounded border border-slate-300 px-2 py-1.5 text-sm"
                  value={narration}
                  onChange={(e) => setNarration(e.target.value)}
                  placeholder="e.g. Opening capital"
                />
              </label>
            </div>

            <div className="space-y-2">
              {lines.map((line, idx) => (
                <div key={idx} className="grid grid-cols-4 gap-2">
                  <select
                    className="col-span-2 rounded border border-slate-300 px-2 py-1.5 text-sm"
                    value={line.account || ""}
                    onChange={(e) => updateLine(idx, { account: Number(e.target.value) })}
                  >
                    <option value="">Account</option>
                    {accounts
                      .filter((a) => !a.is_group)
                      .map((a) => (
                        <option key={a.id} value={a.id}>
                          {a.code} — {a.name}
                        </option>
                      ))}
                  </select>
                  <input
                    className="rounded border border-slate-300 px-2 py-1.5 text-sm"
                    placeholder="Debit"
                    value={line.debit}
                    onChange={(e) => updateLine(idx, { debit: e.target.value })}
                  />
                  <input
                    className="rounded border border-slate-300 px-2 py-1.5 text-sm"
                    placeholder="Credit"
                    value={line.credit}
                    onChange={(e) => updateLine(idx, { credit: e.target.value })}
                  />
                </div>
              ))}
              <button
                type="button"
                onClick={() => setLines((prev) => [...prev, { ...emptyLine }])}
                className="text-sm text-slate-600 underline"
              >
                + Add line
              </button>
            </div>

            <div className="flex items-center justify-between text-sm">
              <span className="text-slate-500">
                Debit total: <span className="font-mono">{totalDebit.toFixed(2)}</span> · Credit total:{" "}
                <span className="font-mono">{totalCredit.toFixed(2)}</span>
              </span>
              <span className={isBalanced ? "text-green-700" : "text-red-700"}>
                {isBalanced ? "Balanced" : "Not balanced"}
              </span>
            </div>

            <button
              type="submit"
              disabled={!isBalanced}
              className="rounded bg-slate-900 px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
            >
              Post Entry
            </button>
          </form>
        </section>
      </main>
    </div>
  );
}
