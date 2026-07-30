// Thin fetch client for the Django REST API, proxied same-origin via next.config.ts
// rewrites. Session-cookie auth (see backend/apps/accounts_auth) means every
// unsafe request needs the csrftoken cookie echoed back as X-CSRFToken.

export class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(status: number, body: unknown) {
    super(typeof body === "string" ? body : JSON.stringify(body));
    this.status = status;
    this.body = body;
  }
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");

  if (!["GET", "HEAD", "OPTIONS", "TRACE"].includes(method)) {
    const csrfToken = readCookie("csrftoken");
    if (csrfToken) headers.set("X-CSRFToken", csrfToken);
  }

  const res = await fetch(`/api${path}`, {
    ...options,
    headers,
    credentials: "include",
    cache: "no-store",
  });

  if (res.status === 204) return undefined as T;

  const contentType = res.headers.get("content-type") || "";
  const body = contentType.includes("application/json") ? await res.json() : await res.text();

  if (!res.ok) throw new ApiError(res.status, body);
  return body as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, data?: unknown) =>
    request<T>(path, { method: "POST", body: data !== undefined ? JSON.stringify(data) : undefined }),
  patch: <T>(path: string, data?: unknown) =>
    request<T>(path, { method: "PATCH", body: data !== undefined ? JSON.stringify(data) : undefined }),
};

interface Page<T> {
  results: T[];
  next: string | null;
}

// DRF paginates at 50/page by default — list endpoints below all have (or
// will grow past) more than that. Follows `next` until exhausted instead of
// silently returning only the first page.
async function fetchAllPages<T>(path: string): Promise<T[]> {
  const all: T[] = [];
  let next: string | null = path;
  while (next) {
    const page: Page<T> = await api.get<Page<T>>(next);
    all.push(...page.results);
    if (!page.next) break;
    const url = new URL(page.next);
    next = `${url.pathname}${url.search}`.replace(/^\/api/, "");
  }
  return all;
}

export async function fetchCsrfToken(): Promise<void> {
  await api.get("/auth/csrf");
}

export interface CurrentUser {
  id: number;
  username: string;
  email: string;
  groups: string[];
  is_superuser: boolean;
}

export async function login(username: string, password: string): Promise<CurrentUser> {
  await fetchCsrfToken();
  return api.post<CurrentUser>("/auth/login", { username, password });
}

export async function logout(): Promise<void> {
  await api.post("/auth/logout");
}

export async function fetchCurrentUser(): Promise<CurrentUser> {
  return api.get<CurrentUser>("/auth/me");
}

export interface Account {
  id: number;
  code: string;
  name: string;
  type: "asset" | "liability" | "equity" | "income" | "expense";
  parent: number | null;
  is_group: boolean;
  is_active: boolean;
}

export async function fetchAccounts(): Promise<Account[]> {
  return fetchAllPages<Account>("/accounts");
}

export interface LedgerLine {
  date: string;
  narration: string;
  party: string | null;
  debit: string;
  credit: string;
  running_balance: string;
}

export interface LedgerStatement {
  account: { id: number; code: string; name: string };
  opening_balance: string;
  lines: LedgerLine[];
  closing_balance: string;
}

export async function fetchLedgerStatement(accountId: number): Promise<LedgerStatement> {
  return api.get<LedgerStatement>(`/reports/ledger/${accountId}`);
}

export interface JournalLineInput {
  account: number;
  party?: number | null;
  debit: string;
  credit: string;
  description?: string;
}

export async function postJournalEntry(payload: {
  date: string;
  narration?: string;
  lines: JournalLineInput[];
}) {
  return api.post("/journal-entries", payload);
}

export interface Party {
  id: number;
  name: string;
  party_type: "customer" | "vendor" | "both";
  gstin: string;
  email: string;
  phone: string;
  address: string;
  ar_account: number | null;
  ap_account: number | null;
  is_active: boolean;
}

export async function fetchParties(): Promise<Party[]> {
  return fetchAllPages<Party>("/parties");
}

export async function createParty(payload: {
  name: string;
  party_type: string;
  gstin?: string;
  email?: string;
  phone?: string;
  address?: string;
}): Promise<Party> {
  return api.post<Party>("/parties", payload);
}

export async function updateParty(
  id: number,
  payload: Partial<{
    name: string;
    party_type: string;
    gstin: string;
    email: string;
    phone: string;
    address: string;
    is_active: boolean;
  }>
): Promise<Party> {
  return api.patch<Party>(`/parties/${id}`, payload);
}

export interface PartyBalanceRow {
  party_id: number;
  name: string;
  party_type: "customer" | "vendor" | "both";
  receivable: string;
  payable: string;
  net: string;
}

export interface PartyBalances {
  rows: PartyBalanceRow[];
  total_receivable: string;
  total_payable: string;
}

export async function fetchPartyBalances(): Promise<PartyBalances> {
  return api.get<PartyBalances>("/reports/party-balances");
}

export interface BankAccount {
  id: number;
  name: string;
  account_number: string;
  bank_name: string;
  ifsc: string;
  ledger_account: number | null;
  is_active: boolean;
}

export async function fetchBankAccounts(): Promise<BankAccount[]> {
  return fetchAllPages<BankAccount>("/bank-accounts");
}

export async function createBankAccount(payload: {
  name: string;
  account_number?: string;
  bank_name?: string;
  ifsc?: string;
}): Promise<BankAccount> {
  return api.post<BankAccount>("/bank-accounts", payload);
}

export interface InventoryItem {
  id: number;
  name: string;
  description: string;
  generation: string;
  cpu: string;
  config: string;
  unit: string;
  reorder_level: string;
  selling_price: string;
  qty_on_hand: string;
  avg_cost: string;
  is_active: boolean;
}

export async function fetchInventoryItems(): Promise<InventoryItem[]> {
  return fetchAllPages<InventoryItem>("/inventory-items");
}

export async function createInventoryItem(payload: {
  name: string;
  description?: string;
  generation?: string;
  cpu?: string;
  config?: string;
  unit?: string;
  reorder_level?: string;
  selling_price?: string;
}): Promise<InventoryItem> {
  return api.post<InventoryItem>("/inventory-items", payload);
}

export async function updateInventoryItem(
  id: number,
  payload: Partial<{
    name: string;
    description: string;
    generation: string;
    cpu: string;
    config: string;
    unit: string;
    reorder_level: string;
    selling_price: string;
    is_active: boolean;
  }>
): Promise<InventoryItem> {
  return api.patch<InventoryItem>(`/inventory-items/${id}`, payload);
}

export async function recordStockMovement(payload: {
  item: number;
  qty: string;
  unit_cost?: string;
  movement_type: "opening" | "adjustment";
  note?: string;
}) {
  return api.post("/stock-movements", payload);
}

export interface StockValuation {
  items: {
    id: number;
    name: string;
    unit: string;
    qty_on_hand: string;
    avg_cost: string;
    selling_price: string;
    value: string;
  }[];
  total_value: string;
}

export async function fetchStockValuation(): Promise<StockValuation> {
  return api.get<StockValuation>("/reports/stock-valuation");
}

export interface PurchaseBillLineInput {
  item: number;
  qty: string;
  unit_cost: string;
  tax_rate?: string;
}

export interface PurchaseBill {
  id: number;
  vendor: number;
  vendor_name: string;
  bill_number: string;
  date: string;
  due_date: string | null;
  subtotal: string;
  tax_amount: string;
  total_amount: string;
  journal_entry: number;
  created_at: string;
  lines: {
    id: number;
    item: number;
    item_name: string;
    qty: string;
    unit_cost: string;
    tax_rate: string;
  }[];
}

export async function fetchPurchaseBills(): Promise<PurchaseBill[]> {
  return fetchAllPages<PurchaseBill>("/purchase-bills");
}

export async function createPurchaseBill(payload: {
  vendor: number;
  bill_number?: string;
  date: string;
  lines: PurchaseBillLineInput[];
}): Promise<PurchaseBill> {
  return api.post<PurchaseBill>("/purchase-bills", payload);
}

export interface SalesInvoiceLineInput {
  item: number;
  qty: string;
  unit_price: string;
  tax_rate?: string;
}

export interface SalesInvoice {
  id: number;
  customer: number;
  customer_name: string;
  invoice_number: string;
  date: string;
  due_date: string | null;
  subtotal: string;
  tax_amount: string;
  total_amount: string;
  cogs_amount: string;
  journal_entry: number;
  created_at: string;
  lines: {
    id: number;
    item: number;
    item_name: string;
    qty: string;
    unit_price: string;
    tax_rate: string;
    unit_cost: string;
  }[];
}

export async function fetchSalesInvoices(): Promise<SalesInvoice[]> {
  return fetchAllPages<SalesInvoice>("/sales-invoices");
}

export async function createSalesInvoice(payload: {
  customer: number;
  invoice_number?: string;
  date: string;
  lines: SalesInvoiceLineInput[];
}): Promise<SalesInvoice> {
  return api.post<SalesInvoice>("/sales-invoices", payload);
}

export interface Payment {
  id: number;
  direction: "in" | "out";
  party: number;
  party_name: string;
  bank_account: number;
  bank_account_name: string;
  amount: string;
  date: string;
  method: string;
  reference: string;
  journal_entry: number;
  created_at: string;
  allocations: { id: number; target_type: string; target_id: number; allocated_amount: string }[];
}

export async function fetchPayments(): Promise<Payment[]> {
  return fetchAllPages<Payment>("/payments");
}

export async function createPayment(payload: {
  direction: "in" | "out";
  party: number;
  bank_account: number;
  amount: string;
  date: string;
  method?: string;
  reference?: string;
  allocations?: { target_type: "salesinvoice" | "purchasebill"; target_id: number; amount: string }[];
}): Promise<Payment> {
  return api.post<Payment>("/payments", payload);
}

export interface AgingRow {
  id: number;
  number: string;
  party: string;
  date: string;
  due_date: string;
  total_amount: string;
  outstanding: string;
  age_days: number;
  bucket: string;
}

export interface AgingReport {
  as_of: string;
  rows: AgingRow[];
  buckets: Record<string, string>;
  total_outstanding: string;
}

export async function fetchAgingReport(kind: "receivable" | "payable"): Promise<AgingReport> {
  return api.get<AgingReport>(`/reports/aging/${kind}`);
}

export interface ProfitAndLoss {
  date_from: string;
  date_to: string;
  income: { code: string; name: string; amount: string }[];
  income_total: string;
  expenses: { code: string; name: string; amount: string }[];
  expense_total: string;
  net_profit: string;
}

export async function fetchProfitAndLoss(dateFrom: string, dateTo: string): Promise<ProfitAndLoss> {
  return api.get<ProfitAndLoss>(`/reports/profit-and-loss?date_from=${dateFrom}&date_to=${dateTo}`);
}

export interface BalanceSheet {
  as_of: string;
  assets: { code: string; name: string; amount: string }[];
  assets_total: string;
  liabilities: { code: string; name: string; amount: string }[];
  liabilities_total: string;
  equity: { code: string; name: string; amount: string }[];
  equity_total: string;
  retained_earnings: string;
  total_liabilities_and_equity: string;
  balanced: boolean;
}

export async function fetchBalanceSheet(asOf?: string): Promise<BalanceSheet> {
  return api.get<BalanceSheet>(`/reports/balance-sheet${asOf ? `?as_of=${asOf}` : ""}`);
}

export async function exportStockToSheets(): Promise<{ tab: string; rows_written: number }> {
  return api.post("/sheets-sync/export");
}

export interface SheetsDiffRow {
  row: number;
  name: string;
  error?: string;
  item_id?: number;
  current_qty?: string;
  new_qty?: string;
  delta?: string;
}

export async function previewSheetsImport(): Promise<{ diff: SheetsDiffRow[] }> {
  return api.get("/sheets-sync/preview-import");
}

export async function applySheetsImport() {
  return api.post("/sheets-sync/apply-import");
}
