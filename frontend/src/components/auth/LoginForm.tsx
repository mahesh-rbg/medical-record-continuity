
import { useState } from "react";
import type { FormEvent } from "react";

import {
  Navigate,
  useNavigate,
} from "react-router-dom";

import {
  UserRound,
  Stethoscope,
  LoaderCircle,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

import { authApi } from "@/api/auth";
import { getApiError } from "@/api/client";
import { useAuth } from "@/context/auth-context";
import { AuthLayout } from "@/layouts/AuthLayout";

import type {
  UserRole,
  OTPChallenge,
  VerificationMethod,
} from "@/types/auth";

interface LoginFormProps {
  role: UserRole;
}

export function LoginForm({
  role,
}: LoginFormProps) {
  const navigate = useNavigate();

  const {
    session,
    loading,
    completeLogin,
  } = useAuth();

  const isPatient = role === "patient";

  const [identifier, setIdentifier] =
    useState("");

  const [dob, setDob] = useState("");

  const [method, setMethod] =
    useState<VerificationMethod>(
      isPatient ? "dob" : "otp",
    );

  const [otp, setOtp] = useState("");

  const [challenge, setChallenge] =
    useState<OTPChallenge | null>(null);

  const [busy, setBusy] = useState(false);

  const [error, setError] = useState("");

  const [message, setMessage] =
    useState("");

  const accent = isPatient
    ? "bg-blue-600 hover:bg-blue-700"
    : "bg-emerald-600 hover:bg-emerald-700";

  function resetChallenge() {
    setChallenge(null);
    setOtp("");
    setError("");
    setMessage("");
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault();

    if (busy) return;

    setBusy(true);
    setError("");
    setMessage("");

    try {
      if (isPatient && method === "dob") {
        const result =
          await authApi.patientDOBLogin({
            dummy_aadhaar: identifier,
            date_of_birth: dob,
          });

        completeLogin(result);

        navigate("/patient/dashboard", {
          replace: true,
        });

        return;
      }

      if (!challenge) {
        const result = isPatient
          ? await authApi.requestPatientOTP({
              dummy_aadhaar: identifier,
            })
          : await authApi.requestDoctorOTP({
              doctor_code: identifier
                .trim()
                .toUpperCase(),
            });

        setChallenge(result);

        setMessage(
          "OTP requested. For this prototype, check the backend terminal for the simulated OTP.",
        );

        return;
      }

      const payload = {
        challenge_id: challenge.challenge_id,
        otp,
      };

      const result = isPatient
        ? await authApi.verifyPatientOTP(payload)
        : await authApi.verifyDoctorOTP(payload);

      completeLogin(result);

      navigate(`/${role}/dashboard`, {
        replace: true,
      });
    } catch (err) {
      setError(getApiError(err));
    } finally {
      setBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <LoaderCircle className="size-7 animate-spin" />
      </div>
    );
  }

  if (session.authenticated) {
    return (
      <Navigate
        to={`/${session.role}/dashboard`}
        replace
      />
    );
  }

  return (
    <AuthLayout>
      <div className="rounded-2xl border bg-white p-7 shadow-sm">
        <div className="mb-6">
          {isPatient ? (
            <UserRound className="mb-4 size-10 text-blue-600" />
          ) : (
            <Stethoscope className="mb-4 size-10 text-emerald-600" />
          )}

          <h2 className="text-2xl font-bold">
            {isPatient
              ? "Patient login"
              : "Doctor login"}
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            {isPatient
              ? "Access your medical records securely."
              : "Sign in using your registered doctor ID."}
          </p>
        </div>

        <form
          onSubmit={handleSubmit}
          className="space-y-5"
        >
          <div className="space-y-2">
            <Label htmlFor="identifier">
              {isPatient
                ? "Dummy Aadhaar number"
                : "Doctor ID"}
            </Label>

            <Input
              id="identifier"
              value={identifier}
              disabled={busy || !!challenge}
              placeholder={
                isPatient
                  ? "000000000001"
                  : "DOC000001"
              }
              inputMode={
                isPatient ? "numeric" : "text"
              }
              maxLength={isPatient ? 12 : 20}
              pattern={
                isPatient
                  ? "0000[0-9]{8}"
                  : "[A-Za-z0-9]{3,20}"
              }
              autoComplete="off"
              required
              onChange={(event) =>
                setIdentifier(
                  isPatient
                    ? event.target.value.replace(
                        /\D/g,
                        "",
                      )
                    : event.target.value.toUpperCase(),
                )
              }
            />
          </div>

          {isPatient && (
            <div className="grid grid-cols-2 gap-2">
              <Button
                type="button"
                variant={
                  method === "dob"
                    ? "default"
                    : "outline"
                }
                disabled={busy}
                onClick={() => {
                  setMethod("dob");
                  resetChallenge();
                }}
              >
                Date of birth
              </Button>

              <Button
                type="button"
                variant={
                  method === "otp"
                    ? "default"
                    : "outline"
                }
                disabled={busy}
                onClick={() => {
                  setMethod("otp");
                  resetChallenge();
                }}
              >
                OTP
              </Button>
            </div>
          )}

          {isPatient && method === "dob" && (
            <div className="space-y-2">
              <Label htmlFor="dob">
                Date of birth
              </Label>

              <Input
                id="dob"
                type="date"
                value={dob}
                disabled={busy}
                required
                onChange={(event) =>
                  setDob(event.target.value)
                }
              />
            </div>
          )}

          {method === "otp" && challenge && (
            <div className="space-y-2">
              <Label htmlFor="otp">
                Verification code
              </Label>

              <Input
                id="otp"
                value={otp}
                inputMode="numeric"
                autoComplete="one-time-code"
                placeholder="Enter OTP"
                minLength={6}
                maxLength={6}
                pattern="[0-9]{6}"
                required
                disabled={busy}
                onChange={(event) =>
                  setOtp(
                    event.target.value.replace(
                      /\D/g,
                      "",
                    ),
                  )
                }
              />

              <p className="text-xs text-slate-500">
                OTP validity:{" "}
                {challenge.expires_in_seconds}{" "}
                seconds from request.
              </p>
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700"
            >
              {error}
            </div>
          )}

          {message && (
            <div
              role="status"
              className="rounded-lg border border-blue-200 bg-blue-50 p-3 text-sm text-blue-700"
            >
              {message}
            </div>
          )}

          <Button
            type="submit"
            disabled={busy}
            className={`w-full text-white ${accent}`}
          >
            {busy && (
              <LoaderCircle className="mr-2 size-4 animate-spin" />
            )}

            {busy
              ? "Please wait..."
              : method === "dob"
                ? "Sign in"
                : challenge
                  ? "Verify and sign in"
                  : "Request OTP"}
          </Button>

          {challenge && (
            <Button
              type="button"
              variant="outline"
              className="w-full"
              disabled={busy}
              onClick={resetChallenge}
            >
              Start verification again
            </Button>
          )}
        </form>
      </div>
    </AuthLayout>
  );
}
