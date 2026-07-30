"use client";

import { useEffect, useState, FormEvent } from "react";
import { useAuth } from "@/lib/auth-context";
import { NavBar } from "@/components/NavBar";
import { Party, fetchParties, createParty, updateParty, ApiError } from "@/lib/api";

export default function PartiesPage() {
  const { user, loading: authLoading } = useAuth();
  const [parties, setParties] = useState<Party[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [partyType, setPartyType] = useState("customer");
  const [gstin, setGstin] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [address, setAddress] = useState("");

  function load() {
    setLoading(true);
    fetchParties()
      .then(setParties)
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    if (user) load();
  }, [user]);

  function startEdit(party: Party) {
    setEditingId(party.id);
    setName(party.name);
    setPartyType(party.party_type);
    setGstin(party.gstin);
    setPhone(party.phone);
    setEmail(party.email);
    setAddress(party.address);
    setError(null);
  }

  function cancelEdit() {
    setEditingId(null);
    setName("");
    setPartyType("customer");
    setGstin("");
    setPhone("");
    setEmail("");
    setAddress("");
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const payload = { name, party_type: partyType, gstin, phone, email, address };
      if (editingId) {
        await updateParty(editingId, payload);
      } else {
        await createParty(payload);
      }
      cancelEdit();
      load();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? JSON.stringify(err.body)
          : `Failed to ${editingId ? "update" : "create"} party`
      );
    }
  }

  if (authLoading || !user) return <div className="p-8 text-slate-500">Loading...</div>;

  return (
    <div className="min-h-screen bg-slate-50">
      <NavBar />
      <main className="grid grid-cols-1 gap-6 p-6 md:grid-cols-2">
        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 font-medium text-slate-900">
            Parties (Customers / Vendors) — {parties.length}
          </h2>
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
                  <th className="py-1"></th>
                </tr>
              </thead>
              <tbody>
                {parties.map((p) => (
                  <tr key={p.id} className="border-b border-slate-50">
                    <td className="py-1">{p.name}</td>
                    <td className="py-1 capitalize">{p.party_type}</td>
                    <td className="py-1">{p.gstin}</td>
                    <td className="py-1">{p.phone}</td>
                    <td className="py-1 text-right">
                      <button
                        onClick={() => startEdit(p)}
                        className="text-xs text-slate-600 underline hover:text-slate-900"
                      >
                        Edit
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 font-medium text-slate-900">{editingId ? "Edit Party" : "Add Party"}</h2>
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
            <label className="block text-sm">
              <span className="mb-1 block text-slate-600">Email</span>
              <input
                className="w-full rounded border border-slate-300 px-3 py-2"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              <span className="mb-1 block text-slate-600">Address</span>
              <textarea
                className="w-full rounded border border-slate-300 px-3 py-2"
                rows={3}
                value={address}
                onChange={(e) => setAddress(e.target.value)}
              />
            </label>
            <div className="flex gap-2">
              <button type="submit" className="rounded bg-slate-900 px-4 py-2 text-sm font-medium text-white">
                {editingId ? "Save Changes" : "Add Party"}
              </button>
              {editingId && (
                <button
                  type="button"
                  onClick={cancelEdit}
                  className="rounded border border-slate-300 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>
              )}
            </div>
          </form>
        </section>
      </main>
    </div>
  );
}
