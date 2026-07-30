"use client";

import { useEffect, useState, FormEvent } from "react";
import { useAuth } from "@/lib/auth-context";
import { NavBar } from "@/components/NavBar";
import {
  InventoryItem,
  SheetsDiffRow,
  fetchInventoryItems,
  createInventoryItem,
  updateInventoryItem,
  recordStockMovement,
  exportStockToSheets,
  previewSheetsImport,
  applySheetsImport,
  ApiError,
} from "@/lib/api";

export default function InventoryPage() {
  const { user, loading: authLoading } = useAuth();
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<number | null>(null);
  const [sku, setSku] = useState("");
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [unit, setUnit] = useState("pcs");

  const [movementItem, setMovementItem] = useState<number | "">("");
  const [movementQty, setMovementQty] = useState("");
  const [movementCost, setMovementCost] = useState("");
  const [movementNote, setMovementNote] = useState("");

  const [sheetsMessage, setSheetsMessage] = useState<string | null>(null);
  const [sheetsDiff, setSheetsDiff] = useState<SheetsDiffRow[] | null>(null);
  const isOwner = user?.groups.includes("Owner");

  function load() {
    setLoading(true);
    fetchInventoryItems()
      .then(setItems)
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    if (user) load();
  }, [user]);

  function startEdit(item: InventoryItem) {
    setEditingId(item.id);
    setSku(item.sku);
    setName(item.name);
    setDescription(item.description);
    setUnit(item.unit);
    setError(null);
  }

  function cancelEdit() {
    setEditingId(null);
    setSku("");
    setName("");
    setDescription("");
    setUnit("pcs");
  }

  async function handleSubmitItem(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      if (editingId) {
        await updateInventoryItem(editingId, { sku, name, description, unit });
      } else {
        await createInventoryItem({ sku, name, description, unit });
      }
      cancelEdit();
      load();
    } catch (err) {
      setError(
        err instanceof ApiError
          ? JSON.stringify(err.body)
          : `Failed to ${editingId ? "update" : "create"} item`
      );
    }
  }

  async function handleOpeningStock(e: FormEvent) {
    e.preventDefault();
    setError(null);
    if (!movementItem) return;
    try {
      await recordStockMovement({
        item: movementItem,
        qty: movementQty,
        unit_cost: movementCost || undefined,
        movement_type: "opening",
        note: movementNote,
      });
      setMovementQty("");
      setMovementCost("");
      setMovementNote("");
      load();
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : "Failed to record movement");
    }
  }

  async function handleExport() {
    setSheetsMessage(null);
    try {
      const result = await exportStockToSheets();
      setSheetsMessage(`Wrote ${result.rows_written} row(s) to '${result.tab}'`);
    } catch (err) {
      setSheetsMessage(err instanceof ApiError ? String((err.body as { detail?: string })?.detail ?? "Export failed") : "Export failed");
    }
  }

  async function handlePreviewImport() {
    setSheetsMessage(null);
    try {
      const result = await previewSheetsImport();
      setSheetsDiff(result.diff);
    } catch (err) {
      setSheetsMessage(err instanceof ApiError ? String((err.body as { detail?: string })?.detail ?? "Preview failed") : "Preview failed");
    }
  }

  async function handleApplyImport() {
    setSheetsMessage(null);
    try {
      await applySheetsImport();
      setSheetsMessage("Import applied.");
      setSheetsDiff(null);
      load();
    } catch (err) {
      setSheetsMessage(err instanceof ApiError ? String((err.body as { detail?: string })?.detail ?? "Import failed") : "Import failed");
    }
  }

  if (authLoading || !user) return <div className="p-8 text-neutral-500">Loading...</div>;

  return (
    <div className="min-h-screen bg-neutral-950">
      <NavBar />
      <main className="grid grid-cols-1 gap-6 p-6 md:grid-cols-3">
        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4 md:col-span-2">
          <h2 className="mb-3 font-medium text-neutral-100">Inventory Items</h2>
          {loading ? (
            <p className="text-sm text-neutral-500">Loading...</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-neutral-800 text-left text-neutral-500">
                  <th className="py-1">SKU</th>
                  <th className="py-1">Name</th>
                  <th className="py-1">Unit</th>
                  <th className="py-1 text-right">Qty on hand</th>
                  <th className="py-1 text-right">Avg cost</th>
                  <th className="py-1"></th>
                </tr>
              </thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.id} className="border-b border-neutral-900">
                    <td className="py-1">{item.sku}</td>
                    <td className="py-1">{item.name}</td>
                    <td className="py-1">{item.unit}</td>
                    <td className="py-1 text-right font-mono">{item.qty_on_hand}</td>
                    <td className="py-1 text-right font-mono">{item.avg_cost}</td>
                    <td className="py-1 text-right">
                      <button
                        onClick={() => startEdit(item)}
                        className="text-xs text-neutral-400 underline hover:text-neutral-100"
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

        <div className="space-y-6">
          <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
            <h2 className="mb-3 font-medium text-neutral-100">{editingId ? "Edit Item" : "Add Item"}</h2>
            {error && <div className="mb-3 rounded bg-red-950 px-3 py-2 text-sm text-red-400">{error}</div>}
            <form onSubmit={handleSubmitItem} className="space-y-3">
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">SKU</span>
                <input
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={sku}
                  onChange={(e) => setSku(e.target.value)}
                  required
                />
              </label>
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Name</span>
                <input
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </label>
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Description</span>
                <textarea
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  rows={3}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Optional details — condition, specs, notes..."
                />
              </label>
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Unit</span>
                <input
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={unit}
                  onChange={(e) => setUnit(e.target.value)}
                />
              </label>
              <div className="flex gap-2">
                <button type="submit" className="rounded bg-neon px-4 py-2 text-sm font-medium text-black">
                  {editingId ? "Save Changes" : "Add Item"}
                </button>
                {editingId && (
                  <button
                    type="button"
                    onClick={cancelEdit}
                    className="rounded border border-neutral-700 px-4 py-2 text-sm text-neutral-300 hover:bg-neutral-950"
                  >
                    Cancel
                  </button>
                )}
              </div>
            </form>
          </section>

          <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
            <h2 className="mb-3 font-medium text-neutral-100">Record Opening Stock</h2>
            <form onSubmit={handleOpeningStock} className="space-y-3">
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Item</span>
                <select
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={movementItem}
                  onChange={(e) => setMovementItem(Number(e.target.value))}
                  required
                >
                  <option value="">Select item</option>
                  {items.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.sku} — {item.name}
                    </option>
                  ))}
                </select>
              </label>
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Quantity</span>
                <input
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={movementQty}
                  onChange={(e) => setMovementQty(e.target.value)}
                  required
                />
              </label>
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Unit cost</span>
                <input
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={movementCost}
                  onChange={(e) => setMovementCost(e.target.value)}
                  required
                />
              </label>
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Note</span>
                <input
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={movementNote}
                  onChange={(e) => setMovementNote(e.target.value)}
                />
              </label>
              <button type="submit" className="rounded bg-neon px-4 py-2 text-sm font-medium text-black">
                Record
              </button>
            </form>
          </section>

          {isOwner && (
            <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
              <h2 className="mb-3 font-medium text-neutral-100">Google Sheets Sync</h2>
              {sheetsMessage && (
                <div className="mb-3 rounded bg-neutral-950 px-3 py-2 text-sm text-neutral-300">{sheetsMessage}</div>
              )}
              <div className="flex flex-wrap gap-2">
                <button
                  onClick={handleExport}
                  className="rounded border border-neutral-700 px-3 py-1.5 text-sm hover:bg-neutral-950"
                >
                  Sync now (export)
                </button>
                <button
                  onClick={handlePreviewImport}
                  className="rounded border border-neutral-700 px-3 py-1.5 text-sm hover:bg-neutral-950"
                >
                  Preview import
                </button>
              </div>
              {sheetsDiff && (
                <div className="mt-3">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-neutral-800 text-left text-neutral-500">
                        <th className="py-1">Row</th>
                        <th className="py-1">SKU</th>
                        <th className="py-1 text-right">Current</th>
                        <th className="py-1 text-right">New</th>
                        <th className="py-1 text-right">Delta</th>
                        <th className="py-1">Error</th>
                      </tr>
                    </thead>
                    <tbody>
                      {sheetsDiff.map((row) => (
                        <tr key={row.row} className={`border-b border-neutral-900 ${row.error ? "bg-red-950" : ""}`}>
                          <td className="py-1">{row.row}</td>
                          <td className="py-1">{row.sku}</td>
                          <td className="py-1 text-right font-mono">{row.current_qty ?? "—"}</td>
                          <td className="py-1 text-right font-mono">{row.new_qty ?? "—"}</td>
                          <td className="py-1 text-right font-mono">{row.delta ?? "—"}</td>
                          <td className="py-1 text-red-400">{row.error ?? ""}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <button
                    onClick={handleApplyImport}
                    disabled={sheetsDiff.some((r) => r.error)}
                    className="mt-3 rounded bg-neon px-4 py-2 text-sm font-medium text-black disabled:opacity-50"
                  >
                    Confirm & apply import
                  </button>
                </div>
              )}
            </section>
          )}
        </div>
      </main>
    </div>
  );
}
