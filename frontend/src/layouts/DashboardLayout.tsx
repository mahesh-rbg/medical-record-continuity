
import { useState } from "react";
import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";

import {
  HeartPulse,
  LogOut,
  ShieldCheck,
  LoaderCircle,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/auth-context";
import { getApiError } from "@/api/client";

interface DashboardLayoutProps {
  children: ReactNode;
}

export function DashboardLayout({
  children,
}: DashboardLayoutProps) {
  const navigate = useNavigate();
  const { session, logout } = useAuth();

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const name =
    session.patient?.full_name ??
    session.doctor?.full_name ??
    "User";

  const expiry = session.expires_at
    ? new Date(
        /(?:Z|[+-]\d{2}:\d{2})$/.test(
          session.expires_at,
        )
          ? session.expires_at
          : `${session.expires_at}Z`,
      ).toLocaleString()
    : "Unavailable";

  async function handleLogout() {
    setBusy(true);
    setError("");

    try {
      await logout();
      navigate("/", { replace: true });
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="min-h-screen bg-slate-50">
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-5">
          <div className="flex items-center gap-3">
            <HeartPulse className="size-9 text-blue-600" />

            <div>
              <h1 className="font-bold">
                Medical Record Continuity
              </h1>

              <p className="text-xs capitalize text-slate-500">
                {session.role} portal
              </p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            <div className="text-right">
              <p className="text-sm font-semibold">
                {name}
              </p>

              <p className="text-xs text-emerald-600">
                Authenticated
              </p>
            </div>

            <Button
              variant="outline"
              disabled={busy}
              onClick={handleLogout}
            >
              {busy ? (
                <LoaderCircle className="size-4 animate-spin" />
              ) : (
                <LogOut className="size-4" />
              )}

              Logout
            </Button>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-7xl px-6 py-8">
        {error && (
          <div
            role="alert"
            className="mb-5 rounded-lg bg-red-50 p-3 text-sm text-red-700"
          >
            {error}
          </div>
        )}

        <div className="mb-6 flex flex-wrap items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-800">
          <ShieldCheck className="size-5" />
          Session active. Expires: {expiry}
        </div>

        {children}
      </section>
    </main>
  );
}
