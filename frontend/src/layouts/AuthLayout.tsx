
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import {
  HeartPulse,
  ArrowLeft,
  ShieldCheck,
} from "lucide-react";

interface AuthLayoutProps {
  children: ReactNode;
}

export function AuthLayout({
  children,
}: AuthLayoutProps) {
  return (
    <main className="min-h-screen bg-slate-50">
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-7xl items-center gap-3 px-6 py-5">
          <HeartPulse className="size-9 text-blue-600" />

          <div>
            <h1 className="font-bold text-slate-900">
              Medical Record Continuity
            </h1>

            <p className="text-xs text-slate-500">
              Healthcare Continuity Platform
            </p>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-md px-4 py-12">
        <Link
          to="/"
          className="mb-6 inline-flex items-center gap-2 text-sm text-slate-600 hover:text-blue-600"
        >
          <ArrowLeft className="size-4" />
          Back to home
        </Link>

        {children}

        <div className="mt-6 flex items-center justify-center gap-2 text-xs text-slate-500">
          <ShieldCheck className="size-4 text-emerald-600" />
          Academic prototype — fictional data only
        </div>
      </section>
    </main>
  );
}
