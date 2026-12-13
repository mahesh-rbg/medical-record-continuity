
import { useState } from "react"
import { Menu, ShieldCheck, UserRound } from "lucide-react"

import {
  Outlet,
  useNavigate,
} from "react-router-dom"

import { useAuth } from "@/context/auth-context"
import { getApiError } from "@/api/client"

import { PatientSidebar } from "@/components/patient/PatientSidebar"

import {
  Sheet,
  SheetContent,
  SheetTitle,
  SheetDescription,
  SheetTrigger,
} from "@/components/ui/sheet"

export default function PatientDashboardLayout() {
  const { session, logout } = useAuth()

  const navigate = useNavigate()

  const [mobileOpen, setMobileOpen] = useState(false)
  const [loggingOut, setLoggingOut] = useState(false)
  const [logoutError, setLogoutError] = useState<string | null>(
    null,
  )

  async function handleLogout() {
    setLoggingOut(true)
    setLogoutError(null)

    try {
      await logout()

      setMobileOpen(false)

      navigate("/patient/login", {
        replace: true,
      })
    } catch (error) {
      setLogoutError(getApiError(error))
    } finally {
      setLoggingOut(false)
    }
  }

  const patient = session.patient

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <div className="fixed inset-y-0 left-0 z-40 hidden lg:block">
        <PatientSidebar
          onLogout={handleLogout}
          loggingOut={loggingOut}
        />
      </div>

      <div className="min-w-0 lg:ml-64">
        <header className="sticky top-0 z-30 flex min-h-16 items-center justify-between gap-4 border-b bg-white px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="lg:hidden">
              <Sheet
                open={mobileOpen}
                onOpenChange={setMobileOpen}
              >
                <SheetTrigger
                  aria-label="Open patient navigation"
                  className="rounded-lg border p-2 hover:bg-slate-100"
                >
                  <Menu className="size-5" />
                </SheetTrigger>

                <SheetContent
                  side="left"
                  className="w-64 border-0 bg-slate-950 p-0"
                  showCloseButton={false}
                >
                  <SheetTitle className="sr-only">
                    Patient navigation
                  </SheetTitle>

                  <SheetDescription className="sr-only">
                    Navigate your patient portal.
                  </SheetDescription>

                  <PatientSidebar
                    onClose={() => setMobileOpen(false)}
                    onLogout={handleLogout}
                    loggingOut={loggingOut}
                  />
                </SheetContent>
              </Sheet>
            </div>

            <div>
              <p className="font-semibold">
                Patient Portal
              </p>

              <p className="hidden text-xs text-slate-500 sm:block">
                Medical Record Continuity System
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden items-center gap-1.5 text-xs font-medium text-teal-700 md:flex">
              <ShieldCheck className="size-4" />
              Authenticated
            </div>

            <div className="flex items-center gap-2 border-l pl-3">
              <div className="rounded-full bg-teal-50 p-2.5">
                <UserRound className="size-5 text-teal-700" />
              </div>

              <div className="hidden sm:block">
                <p className="max-w-48 truncate text-sm font-semibold">
                  {patient?.full_name ?? "Patient"}
                </p>

                <p className="text-xs text-slate-500">
                  {patient?.patient_code}
                </p>
              </div>
            </div>
          </div>
        </header>
<main className="mx-auto max-w-[1600px] space-y-6 p-4 sm:p-6">
        

          {logoutError && (
            <div
              role="alert"
              className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700"
            >
              {logoutError}
            </div>
          )}

          <Outlet />
        </main>

        <footer className="border-t px-6 py-5 text-center text-xs text-slate-500">
          Medical Record Continuity System · Team 17
        </footer>
      </div>
    </div>
  )
}
