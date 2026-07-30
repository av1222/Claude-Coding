"use client";

import { useEffect, useMemo, useState, FormEvent } from "react";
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

type SortKey = "name" | "price" | "qty";
type StockFilter = "all" | "in_stock" | "out_of_stock";

export default function InventoryPage() {
  const { user, loading: authLoading } = useAuth();
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [sortKey, setSortKey] = useState<SortKey>("name");
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");
  const [stockFilter, setStockFilter] = useState<StockFilter>("all");

  const [editingId, setEditingId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [generation, setGeneration] = useState("");
  const [cpu, setCpu] = useState("");
  const [config, setConfig] = useState("");
  const [unit, setUnit] = useState("pcs");
  const [sellingPrice, setSellingPrice] = useState("");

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

  const visibleItems = useMemo(() => {
    let list = items;
    if (stockFilter === "in_stock") list = list.filter((i) => Number(i.qty_on_hand) > 0);
    if (stockFilter === "out_of_stock") list = list.filter((i) => Number(i.qty_on_hand) <= 0);

    const sorted = [...list].sort((a, b) => {
      let cmp = 0;
      if (sortKey === "name") cmp = a.name.localeCompare(b.name);
      if (sortKey === "price") cmp = Number(a.selling_price) - Number(b.selling_price);
      if (sortKey === "qty") cmp = Number(a.qty_on_hand) - Number(b.qty_on_hand);
      return sortDir === "asc" ? cmp : -cmp;
    });
    return sorted;
  }, [items, sortKey, sortDir, stockFilter]);

  function toggleSort(key: SortKey) {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  }

  function startEdit(item: InventoryItem) {
    setEditingId(item.id);
    setName(item.name);
    setDescription(item.description);
    setGeneration(item.generation);
    setCpu(item.cpu);
    setConfig(item.config);
    setUnit(item.unit);
    setSellingPrice(item.selling_price);
    setError(null);
  }

  function cancelEdit() {
    setEditingId(null);
    setName("");
    setDescription("");
    setGeneration("");
    setCpu("");
    setConfig("");
    setUnit("pcs");
    setSellingPrice("");
  }

  async function handleSubmitItem(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const payload = {
        name,
        description,
        generation,
        cpu,
        config,
        unit,
        selling_price: sellingPrice || "0",
      };
      if (editingId) {
        await updateInventoryItem(editingId, payload);
      } else {
        await createInventoryItem(payload);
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

  function sortArrow(key: SortKey) {
    if (sortKey !== key) return "";
    return sortDir === "asc" ? " ▲" : " ▼";
  }

  return (
    <div className="min-h-screen bg-neutral-950">
      <NavBar />
      <main className="grid grid-cols-1 gap-6 p-6 md:grid-cols-3">
        <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4 md:col-span-2">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="font-medium text-neutral-100">Inventory Items — {visibleItems.length}</h2>
            <div className="flex gap-1 text-xs">
              {(["all", "in_stock", "out_of_stock"] as StockFilter[]).map((f) => (
                <button
                  key={f}
                  onClick={() => setStockFilter(f)}
                  className={`rounded px-2 py-1 ${
                    stockFilter === f ? "bg-neon text-black" : "border border-neutral-700 text-neutral-300"
                  }`}
                >
                  {f === "all" ? "All" : f === "in_stock" ? "In stock" : "Out of stock"}
                </button>
              ))}
            </div>
          </div>
          {loading ? (
            <p className="text-sm text-neutral-500">Loading...</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-neutral-800 text-left text-neutral-500">
                    <th className="cursor-pointer select-none py-1" onClick={() => toggleSort("name")}>
                      Name{sortArrow("name")}
                    </th>
                    <th className="py-1">Description</th>
                    <th className="py-1">Gen</th>
                    <th className="py-1">CPU</th>
                    <th className="py-1">Config</th>
                    <th className="cursor-pointer select-none py-1 text-right" onClick={() => toggleSort("price")}>
                      Price{sortArrow("price")}
                    </th>
                    <th className="cursor-pointer select-none py-1 text-right" onClick={() => toggleSort("qty")}>
                      Qty{sortArrow("qty")}
                    </th>
                    <th className="py-1 text-right">Avg cost</th>
                    <th className="py-1"></th>
                  </tr>
                </thead>
                <tbody>
                  {visibleItems.map((item) => (
                    <tr key={item.id} className="border-b border-neutral-900">
                      <td className="py-1">{item.name}</td>
                      <td className="max-w-[16rem] truncate py-1 text-neutral-400" title={item.description}>
                        {item.description}
                      </td>
                      <td className="py-1">{item.generation}</td>
                      <td className="py-1">{item.cpu}</td>
                      <td className="py-1">{item.config}</td>
                      <td className="py-1 text-right font-mono">{item.selling_price}</td>
                      <td
                        className={`py-1 text-right font-mono ${
                          Number(item.qty_on_hand) <= 0 ? "text-red-400" : ""
                        }`}
                      >
                        {item.qty_on_hand}
                      </td>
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
            </div>
          )}
        </section>

        <div className="space-y-6">
          <section className="rounded-lg border border-neutral-800 bg-neutral-900 p-4">
            <h2 className="mb-3 font-medium text-neutral-100">{editingId ? "Edit Item" : "Add Item"}</h2>
            {error && <div className="mb-3 rounded bg-red-950 px-3 py-2 text-sm text-red-400">{error}</div>}
            <form onSubmit={handleSubmitItem} className="space-y-3">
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
                  rows={2}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Condition, specs, notes..."
                />
              </label>
              <div className="grid grid-cols-2 gap-2">
                <label className="block text-sm">
                  <span className="mb-1 block text-neutral-400">Generation</span>
                  <input
                    className="w-full rounded border border-neutral-700 px-3 py-2"
                    value={generation}
                    onChange={(e) => setGeneration(e.target.value)}
                    placeholder="e.g. 10th Gen"
                  />
                </label>
                <label className="block text-sm">
                  <span className="mb-1 block text-neutral-400">CPU</span>
                  <input
                    className="w-full rounded border border-neutral-700 px-3 py-2"
                    value={cpu}
                    onChange={(e) => setCpu(e.target.value)}
                    placeholder="e.g. i5"
                  />
                </label>
              </div>
              <label className="block text-sm">
                <span className="mb-1 block text-neutral-400">Config</span>
                <input
                  className="w-full rounded border border-neutral-700 px-3 py-2"
                  value={config}
                  onChange={(e) => setConfig(e.target.value)}
                  placeholder="e.g. 8GB RAM / 256GB SSD"
                />
              </label>
              <div className="grid grid-cols-2 gap-2">
                <label className="block text-sm">
                  <span className="mb-1 block text-neutral-400">Unit</span>
                  <input
                    className="w-full rounded border border-neutral-700 px-3 py-2"
                    value={unit}
                    onChange={(e) => setUnit(e.target.value)}
                  />
                </label>
                <label className="block text-sm">
                  <span className="mb-1 block text-neutral-400">Selling price</span>
                  <input
                    className="w-full rounded border border-neutral-700 px-3 py-2"
                    value={sellingPrice}
                    onChange={(e) => setSellingPrice(e.target.value)}
                    placeholder="0.00"
                  />
                </label>
              </div>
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
                      {item.name}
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
                        <th className="py-1">Name</th>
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
                          <td className="py-1">{row.name}</td>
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
                    Confirm &amp; apply import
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
