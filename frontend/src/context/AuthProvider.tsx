
import {
  useCallback,
  useEffect,
  useState,
} from "react";

import type { ReactNode } from "react";

import axios from "axios";

import { authApi } from "@/api/auth";
import { getApiError } from "@/api/client";

import {
  AuthContext,
  anonymousSession,
} from "./auth-context";

import type {
  AuthenticationResponse,
  HospitalAffiliation,
  SessionStatus,
} from "@/types/auth";

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({
  children,
}: AuthProviderProps) {
  const [session, setSession] =
    useState<SessionStatus>(anonymousSession);

  const [hospitals, setHospitals] =
    useState<HospitalAffiliation[]>([]);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState<string | null>(null);

  const clearSession = useCallback(() => {
    setSession(anonymousSession);
    setHospitals([]);
  }, []);

 const refreshSession = useCallback(async () => {
  try {
    const current = await authApi.getSession();

    setError(null);

      if (!current.authenticated) {
        clearSession();
        return;
      }

      if (current.role === "doctor") {
        const affiliations =
          await authApi.getDoctorHospitals();

        setHospitals(affiliations);
      } else {
        setHospitals([]);
      }

      setSession(current);
    } catch (err) {
      clearSession();
      setError(getApiError(err));
    } finally {
      setLoading(false);
    }
  }, [clearSession]);

 useEffect(() => {
  const timer = window.setTimeout(() => {
    void refreshSession();
  }, 0);

  return () => {
    window.clearTimeout(timer);
  };
}, [refreshSession]);

  const completeLogin = useCallback(
    (response: AuthenticationResponse) => {
      setSession({
        authenticated: true,
        role: response.role,
        expires_at: response.expires_at,
        patient: response.patient,
        doctor: response.doctor,
      });

      setHospitals(response.hospitals);
      setError(null);
      setLoading(false);
    },
    [],
  );

  const logout = useCallback(async () => {
    try {
      await authApi.logout();
    } catch (err) {
      if (
        !axios.isAxiosError(err) ||
        err.response?.status !== 401
      ) {
        throw err;
      }
    }

    clearSession();
    setError(null);
  }, [clearSession]);

  useEffect(() => {
    if (!session.authenticated) {
      return;
    }

    const timer = window.setInterval(() => {
      void refreshSession();
    }, 30000);

    return () => {
      window.clearInterval(timer);
    };
  }, [
    session.authenticated,
    refreshSession,
  ]);

  return (
    <AuthContext.Provider
      value={{
        session,
        hospitals,
        loading,
        error,
        completeLogin,
        refreshSession,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
