
import { Link } from "react-router-dom";

import {
  HeartPulse,
  UserRound,
  Stethoscope,
  ShieldCheck,
  ArrowRight,
} from "lucide-react";

export function HomePage() {
  return (
    <main className="min-h-screen bg-slate-50">
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-7xl items-center gap-3 px-6 py-5">
          <HeartPulse className="size-9 text-blue-600" />

          <div>
            <h1 className="font-bold">
              Medical Record Continuity System
            </h1>

            <p className="text-xs text-slate-500">
              Healthcare Continuity Platform
            </p>
          </div>
        </div>
      </header>

      <section className="mx-auto max-w-5xl px-6 py-16">
        <div className="mb-12 text-center">
          <h2 className="text-4xl font-bold tracking-tight text-slate-900 md:text-5xl">
            Your health records.
            <span className="block text-blue-600">
              Connected care.
            </span>
          </h2>

          <p className="mx-auto mt-5 max-w-xl text-slate-600">
            Maintain continuity of medical records
            across hospitals, doctors and patient
            visits through a unified healthcare
            platform.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          <div className="rounded-2xl border bg-white p-8 shadow-sm">
            <UserRound className="mb-5 size-12 text-blue-600" />

            <h3 className="text-2xl font-bold">
              Patient portal
            </h3>

            <p className="my-4 text-slate-600">
              View your medical history,
              prescriptions, lab reports,
              referrals and follow-ups.
            </p>

            <Link
              to="/patient/login"
              className="flex items-center justify-center gap-2 rounded-lg bg-blue-600 px-5 py-3 font-medium text-white hover:bg-blue-700"
            >
              Patient login
              <ArrowRight className="size-4" />
            </Link>
          </div>

          <div className="rounded-2xl border bg-white p-8 shadow-sm">
            <Stethoscope className="mb-5 size-12 text-emerald-600" />

            <h3 className="text-2xl font-bold">
              Doctor portal
            </h3>

            <p className="my-4 text-slate-600">
              Verify patients, review medical
              history, document hospital visits
              and manage referrals.
            </p>

            <Link
              to="/doctor/login"
              className="flex items-center justify-center gap-2 rounded-lg bg-emerald-600 px-5 py-3 font-medium text-white hover:bg-emerald-700"
            >
              Doctor login
              <ArrowRight className="size-4" />
            </Link>
          </div>
        </div>

        <div className="mt-10 flex items-center justify-center gap-2 text-sm text-slate-500">
          <ShieldCheck className="size-5 text-emerald-600" />
          Academic prototype — fictional data only
        </div>
      </section>

      <footer className="border-t py-6 text-center text-xs text-slate-500">
        Team 17 | Patient Referral and Medical
        Record Continuity Project
      </footer>
    </main>
  );
}
