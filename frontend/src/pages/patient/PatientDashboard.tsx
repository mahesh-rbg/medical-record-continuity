
import {
  UserRound,
  FileText,
  Pill,
  FlaskConical,
  CalendarDays,
  Activity,
  ArrowRightLeft,
  ClipboardCheck,
  ShieldCheck,
} from "lucide-react";

import { DashboardLayout } from "@/layouts/DashboardLayout";
import { useAuth } from "@/context/auth-context";

const modules = [
  { name: "Patient profile", icon: UserRound },
  { name: "Medical records", icon: FileText },
  { name: "Prescriptions", icon: Pill },
  { name: "Lab reports", icon: FlaskConical },
  { name: "Appointments", icon: CalendarDays },
  { name: "Health trends", icon: Activity },
  { name: "Referrals", icon: ArrowRightLeft },
  { name: "Follow-ups", icon: ClipboardCheck },
  { name: "Access history", icon: ShieldCheck },
];

export function PatientDashboard() {
  const { session } = useAuth();

  return (
    <DashboardLayout>
      <h2 className="text-3xl font-bold">
        Patient dashboard
      </h2>

      <p className="mt-2 text-slate-600">
        Welcome, {session.patient?.full_name}
      </p>

      <div className="my-6 rounded-xl border bg-white p-6">
        <p className="text-sm text-slate-500">
          Patient ID
        </p>

        <p className="mt-1 text-xl font-semibold">
          {session.patient?.patient_code}
        </p>

        <p className="mt-3 text-sm text-blue-600">
          Read-only clinical access
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {modules.map(({ name, icon: Icon }) => (
          <div
            key={name}
            className="rounded-xl border bg-white p-6"
          >
            <Icon className="mb-4 size-8 text-blue-600" />

            <h3 className="font-semibold">
              {name}
            </h3>

            <p className="mt-2 text-xs text-slate-500">
              Module pending implementation
            </p>
          </div>
        ))}
      </div>
    </DashboardLayout>
  );
}
