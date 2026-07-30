"use client";

import { useState, FormEvent } from "react";
import { useRouter } from "next/navigation";
import { login, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";

export default function LoginPage() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const router = useRouter();
  const { refresh } = useAuth();

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(username, password);
      await refresh();
      router.replace("/");
    } catch (err) {
      const detail =
        err instanceof ApiError && err.body && typeof err.body === "object" && "detail" in err.body
          ? String((err.body as { detail: unknown }).detail)
          : "Login failed";
      setError(detail);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-neutral-950 p-4">
      <form
        onSubmit={handleSubmit}
        className="w-full max-w-sm rounded-lg border border-neutral-800 bg-neutral-900 p-6 shadow-sm"
      >
        <h1 className="mb-6 text-xl font-semibold text-neutral-100">Sign in</h1>
        {error && (
          <div className="mb-4 rounded bg-red-950 px-3 py-2 text-sm text-red-400">{error}</div>
        )}
        <label className="mb-3 block text-sm">
          <span className="mb-1 block text-neutral-400">Username</span>
          <input
            className="w-full rounded border border-neutral-700 px-3 py-2 text-neutral-100"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoFocus
            required
          />
        </label>
        <label className="mb-4 block text-sm">
          <span className="mb-1 block text-neutral-400">Password</span>
          <input
            type="password"
            className="w-full rounded border border-neutral-700 px-3 py-2 text-neutral-100"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded bg-neon px-3 py-2 text-sm font-medium text-black disabled:opacity-50"
        >
          {submitting ? "Signing in..." : "Sign in"}
        </button>
      </form>
    </div>
  );
}
