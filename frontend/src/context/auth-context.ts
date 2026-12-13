
import {
  createContext,
  useContext,
} from "react";

import type {
  AuthenticationResponse,
  HospitalAffiliation,
  SessionStatus,
} from "@/types/auth";

export interface AuthContextValue {
  session: SessionStatus;
  hospitals: HospitalAffiliation[];
  loading: boolean;
  error: string | null;

  completeLogin: (
    response: AuthenticationResponse,
  ) => void;

  refreshSession: () => Promise<void>;

  logout: () => Promise<void>;
}

export const anonymousSession: SessionStatus = {
  authenticated: false,
  role: null,
  expires_at: null,
  patient: null,
  doctor: null,
};

export const AuthContext =
  createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext);

  if (!context) {
    throw new Error(
      "useAuth must be used within AuthProvider.",
    );
  }

  return context;
}
