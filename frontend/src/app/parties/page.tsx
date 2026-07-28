"use client";

import { useEffect, useState, FormEvent } from "react";
import { useAuth } from "@/lib/auth-context";
import { NavBar } from "@/components/NavBar";
import { Party, fetchParties, createParty, ApiError } from "@/lib/api";

export default function PartiesPage() {
  const { user, loading: authLoading } = useAuth();
  const [parties, setParties] = useState<Party[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [name, setName] = useState("");
  const [partyType, setPartyType] = useState("customer");
  const [gstin, setGstin] = useState("");
  const [phone, setPhone] = useState("");

  function load() {
    setLoading(true);
    fetchParties()
      .then(setParties)
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    if (user) load();
  }, [user]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await createParty({ name, party_type: partyType, gstin, phone });
      setName("");
      setGstin("");
      setPhone("");
      load();
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : "Failed to create party");
    }
  }

  if (authLoading || !user) return <div className="p-8 text-slate-500">Loading...</div>;

  return (
    <div className="min-h-screen bg-slate-50">
      <NavBar />
      <main className="grid grid-cols-1 gap-6 p-6 md:grid-cols-2">
        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 font-medium text-slate-900">Parties (Customers / Vendors)</h2>
          {loading ? (
            <p className="text-sm text-slate-500">Loading...</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-200 text-left text-slate-500">
                  <th className="py-1">Name</th>
                  <th className="py-1">Type</th>
                  <th className="py-1">GSTIN</th>
                  <th className="py-1">Phone</th>
                </tr>
              </thead>
              <tbody>
                {parties.map((p) => (
                  <tr key={p.id} className="border-b border-slate-50">
                    <td className="py-1">{p.name}</td>
                    <td className="py-1 capitalize">{p.party_type}</td>
                    <td className="py-1">{p.gstin}</td>
                    <td className="py-1">{p.phone}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 font-medium text-slate-900">Add Party</h2>
          {error && <div className="mb-3 rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}
          <form onSubmit={handleSubmit} className="space-y-3">
            <label className="block text-sm">
              <span className="mb-1 block text-slate-600">Name</span>
              <input
                className="w-full rounded border border-slate-300 px-3 py-2"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-slate-600">Type</span>
              <select
                className="w-full rounded border border-slate-300 px-3 py-2"
                value={partyType}
                onChange={(e) => setPartyType(e.target.value)}
              >
                <option value="customer">Customer</option>
                <option value="vendor">Vendor</option>
                <option value="both">Both</option>
              </select>
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-slate-600">GSTIN</span>
              <input
                className="w-full rounded border border-slate-300 px-3 py-2"
                value={gstin}
                onChange={(e) => setGstin(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-slate-600">Phone</span>
              <input
                className="w-full rounded border border-slate-300 px-3 py-2"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
            </label>
            <button
              type="submit"
              className="rounded bg-slate-900 px-4 py-2 text-sm font-medium text-white"
            >
              Add Party
            </button>
          </form>
        </section>
      </main>
    </div>
  );
}
