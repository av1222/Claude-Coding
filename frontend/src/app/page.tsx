"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { Account, LedgerStatement, fetchAccounts, fetchLedgerStatement, logout } from "@/lib/api";
import { useRouter } from "next/navigation";

export default function Dashboard() {
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [selected, setSelected] = useState<Account | null>(null);
  const [statement, setStatement] = useState<LedgerStatement | null>(null);
  const [loadingAccounts, setLoadingAccounts] = useState(true);

  useEffect(() => {
    if (!user) return;
    fetchAccounts()
      .then(setAccounts)
      .finally(() => setLoadingAccounts(false));
  }, [user]);

  async function selectAccount(account: Account) {
    if (account.is_group) return;
    setSelected(account);
    setStatement(null);
    const stmt = await fetchLedgerStatement(account.id);
    setStatement(stmt);
  }

  async function handleLogout() {
    await logout();
    router.replace("/login");
  }

  if (authLoading || !user) {
    return <div className="p-8 text-slate-500">Loading...</div>;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="flex items-center justify-between border-b border-slate-200 bg-white px-6 py-4">
        <div>
          <h1 className="text-lg font-semibold text-slate-900">Chart of Accounts</h1>
          <p className="text-sm text-slate-500">
            Signed in as {user.username} ({user.groups.join(", ") || "no role"})
          </p>
        </div>
        <button
          onClick={handleLogout}
          className="rounded border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-100"
        >
          Sign out
        </button>
      </header>

      <main className="grid grid-cols-1 gap-6 p-6 md:grid-cols-2">
        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 font-medium text-slate-900">Accounts</h2>
          {loadingAccounts ? (
            <p className="text-sm text-slate-500">Loading accounts...</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {accounts.map((account) => (
                <li key={account.id}>
                  <button
                    onClick={() => selectAccount(account)}
                    disabled={account.is_group}
                    className={`flex w-full items-center justify-between px-2 py-2 text-left text-sm ${
                      account.is_group
                        ? "font-semibold text-slate-700"
                        : "text-slate-800 hover:bg-slate-50"
                    } ${selected?.id === account.id ? "bg-slate-100" : ""}`}
                  >
                    <span>
                      {account.code} — {account.name}
                    </span>
                    <span className="text-xs uppercase text-slate-400">{account.type}</span>
                  </button>
                </li>
              ))}
            </ul>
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
      </main>
    </div>
  );
}
