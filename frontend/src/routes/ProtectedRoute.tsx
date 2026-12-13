
import {
  Navigate,
  Outlet,
} from "react-router-dom";

import { LoaderCircle } from "lucide-react";

import { useAuth } from "@/context/auth-context";

import type { UserRole } from "@/types/auth";

interface ProtectedRouteProps {
  role: UserRole;
}

export function ProtectedRoute({
  role,
}: ProtectedRouteProps) {
  const { session, loading } = useAuth();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="flex items-center gap-3 text-muted-foreground">
          <LoaderCircle className="size-6 animate-spin" />
          Verifying session...
        </div>
      </div>
    );
  }

  if (!session.authenticated) {
    return (
      <Navigate
        to={`/${role}/login`}
        replace
      />
    );
  }

  if (session.role !== role) {
    return (
      <Navigate
        to={`/${session.role}/dashboard`}
        replace
      />
    );
  }

  return <Outlet />;
}
