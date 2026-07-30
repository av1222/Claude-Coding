"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { logout } from "@/lib/api";

const LINKS = [
  { href: "/", label: "Ledger" },
  { href: "/parties", label: "Parties" },
  { href: "/inventory", label: "Inventory" },
  { href: "/purchases", label: "Purchases" },
  { href: "/sales", label: "Sales" },
  { href: "/payments", label: "Payments" },
  { href: "/reports", label: "Reports" },
];

export function NavBar() {
  const pathname = usePathname();
  const router = useRouter();
  const { user } = useAuth();

  async function handleLogout() {
    await logout();
    router.replace("/login");
  }

  if (!user) return null;

  return (
    <header className="border-b border-neutral-900 bg-black px-6 py-3">
      <div className="flex items-center justify-between">
        <nav className="flex gap-1">
          {LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className={`nav-tab rounded px-3 py-1.5 text-sm font-medium ${
                pathname === link.href ? "nav-tab-active" : "text-neutral-400"
              }`}
            >
              {link.label}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-3">
          <span className="text-sm text-neutral-500">
            {user.username} ({user.groups.join(", ") || "no role"})
          </span>
          <button
            onClick={handleLogout}
            className="nav-tab rounded border border-neutral-800 px-3 py-1.5 text-sm text-neutral-300"
          >
            Sign out
          </button>
        </div>
      </div>
    </header>
  );
}
