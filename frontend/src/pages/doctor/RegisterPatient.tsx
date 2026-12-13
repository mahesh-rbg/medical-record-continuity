
import { useState } from "react"
import type { FormEvent } from "react"

import {
  UserRoundPlus,
  ShieldCheck,
  CheckCircle2,
  LoaderCircle,
  ArrowRight,
} from "lucide-react"

import { Link } from "react-router-dom"

import { doctorApi } from "@/api/doctor"
import { getApiError } from "@/api/client"

import { useDoctor } from "@/context/doctor-context"

import {
  RequireHospital,
} from "@/components/doctor/RequireHospital"

import {
  FormField,
} from "@/components/doctor/FormField"

import {
  formStyles,
} from "@/components/doctor/form-styles"

import type {
  PatientRegistrationRequest,
  PatientRegistrationResponse,
} from "@/types/doctor"


const initialForm = {
  dummy_aadhaar: "",
  full_name: "",
  date_of_birth: "",
  gender: "",
  blood_group: "",
  phone_number: "",
  email: "",
  address: "",
  city: "",
  state: "",
  postal_code: "",
  emergency_contact_name: "",
  emergency_contact_phone: "",
}

type RegistrationForm = typeof initialForm

const bloodGroups = [
  "A+",
  "A-",
  "B+",
  "B-",
  "AB+",
  "AB-",
  "O+",
  "O-",
]

function optional(value: string) {
  return value.trim() || null
}

function todayDate() {
  const date = new Date()

  const year = date.getFullYear()

  const month = String(
    date.getMonth() + 1,
  ).padStart(2, "0")

  const day = String(
    date.getDate(),
  ).padStart(2, "0")

  return `${year}-${month}-${day}`
}


function RegistrationContent({
  hospitalId,
}: {
  hospitalId: number
}) {
  const { selectedHospital } = useDoctor()

  const [form, setForm] =
    useState<RegistrationForm>({
      ...initialForm,
    })

  const [confirmed, setConfirmed] =
    useState(false)

  const [submitting, setSubmitting] =
    useState(false)

  const [error, setError] =
    useState<string | null>(null)

  const [result, setResult] =
    useState<PatientRegistrationResponse | null>(
      null,
    )

  function update(
    field: keyof RegistrationForm,
    value: string,
  ) {
    setForm((previous) => ({
      ...previous,
      [field]: value,
    }))
  }

  function resetForm() {
    setForm({ ...initialForm })
    setConfirmed(false)
    setError(null)
    setResult(null)
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>,
  ) {
    event.preventDefault()

    if (submitting) return

    setError(null)

    if (
      !/^0000\d{8}$/.test(
        form.dummy_aadhaar,
      )
    ) {
      setError(
        "Enter a fictional 12-digit Aadhaar number beginning with 0000.",
      )
      return
    }

    if (form.full_name.trim().length < 2) {
      setError(
        "Patient name must contain at least two characters.",
      )
      return
    }

    if (
      !form.date_of_birth ||
      form.date_of_birth > todayDate()
    ) {
      setError(
        "Enter a valid date of birth.",
      )
      return
    }

    if (
      form.phone_number &&
      !/^\d{10}$/.test(form.phone_number)
    ) {
      setError(
        "Phone number must contain 10 digits.",
      )
      return
    }

    if (
      form.emergency_contact_phone &&
      !/^\d{10}$/.test(
        form.emergency_contact_phone,
      )
    ) {
      setError(
        "Emergency contact phone must contain 10 digits.",
      )
      return
    }

    if (
      form.email &&
      !form.email
        .trim()
        .toLowerCase()
        .endsWith("@example.test")
    ) {
      setError(
        "Use a fictional email ending with @example.test.",
      )
      return
    }

    if (!confirmed) {
      setError(
        "Confirm that all entered information is fictional.",
      )
      return
    }

    const payload: PatientRegistrationRequest = {
      dummy_aadhaar: form.dummy_aadhaar,
      full_name: form.full_name.trim(),
      date_of_birth: form.date_of_birth,
      gender: optional(form.gender),
      blood_group: optional(form.blood_group),
      phone_number: optional(form.phone_number),
      email: optional(form.email),
      address: optional(form.address),
      city: optional(form.city),
      state: optional(form.state),
      postal_code: optional(form.postal_code),
      emergency_contact_name:
        optional(form.emergency_contact_name),
      emergency_contact_phone:
        optional(form.emergency_contact_phone),
    }

    setSubmitting(true)

    try {
      const response =
        await doctorApi.registerPatient(
          hospitalId,
          payload,
        )

      setResult(response)
      setForm({ ...initialForm })
      setConfirmed(false)
    } catch (error) {
      setError(getApiError(error))
    } finally {
      setSubmitting(false)
    }
  }

  if (result) {
    return (
      <section className={formStyles.card}>

        <div className="mx-auto max-w-xl text-center">

          <CheckCircle2 className="mx-auto mb-4 size-14 text-teal-600" />

          <h2 className="text-xl font-bold">
            Patient registered successfully
          </h2>

          <p className="mt-2 text-sm text-slate-500">
            {result.message}
          </p>

          <dl className="mt-6 space-y-4 rounded-xl bg-slate-50 p-5 text-left">

            <div>
              <dt className="text-xs text-slate-500">
                Patient ID
              </dt>

              <dd className="mt-1 font-semibold">
                {result.patient_code}
              </dd>
            </div>

            <div>
              <dt className="text-xs text-slate-500">
                Patient name
              </dt>

              <dd className="mt-1 font-semibold">
                {result.full_name}
              </dd>
            </div>

            <div>
              <dt className="text-xs text-slate-500">
                Masked Aadhaar
              </dt>

              <dd className="mt-1 font-semibold">
                {result.masked_aadhaar}
              </dd>
            </div>
          </dl>

          <div className={`mt-5 text-left ${formStyles.notice}`}>
            Registration does not grant access to
            medical records. Patient verification
            is required separately.
          </div>

          <div className="mt-6 flex flex-wrap justify-center gap-3">

            <Link
              to="/doctor/verify-patient"
              className={formStyles.primaryButton}
            >
              Verify patient
              <ArrowRight className="size-4" />
            </Link>

            <button
              type="button"
              onClick={resetForm}
              className={formStyles.secondaryButton}
            >
              Register another patient
            </button>
          </div>
        </div>
      </section>
    )
  }

  return (
    <form
      onSubmit={handleSubmit}
      autoComplete="off"
      className="space-y-6"
    >

      <div className={formStyles.notice}>
        <div className="flex items-start gap-3">
          <ShieldCheck className="mt-0.5 size-5 shrink-0" />

          <div>
            <p className="font-semibold">
              Fictional data only
            </p>

            <p className="mt-1">
              This academic system must not contain
              real Aadhaar numbers, personal identities
              or real patient information.
            </p>
          </div>
        </div>
      </div>

      {error && (
        <div
          role="alert"
          className={formStyles.error}
        >
          {error}
        </div>
      )}

      <fieldset
        disabled={submitting}
        className={`${formStyles.card} space-y-5`}
      >

        <div className="flex items-center gap-3 border-b pb-4">
          <UserRoundPlus className="size-6 text-teal-700" />

          <div>
            <h2 className="font-semibold">
              Patient identity
            </h2>

            <p className="mt-1 text-xs text-slate-500">
              Registering at{" "}
              {selectedHospital?.hospital_name}
            </p>
          </div>
        </div>

        <div className="grid gap-5 md:grid-cols-2">

          <FormField
            label="Fictional Aadhaar number"
            htmlFor="dummy_aadhaar"
            required
            hint="12 digits beginning with 0000."
          >
            <input
              id="dummy_aadhaar"
              inputMode="numeric"
              pattern="0000[0-9]{8}"
              maxLength={12}
              required
              placeholder="000000000006"
              value={form.dummy_aadhaar}
              onChange={(event) =>
                update(
                  "dummy_aadhaar",
                  event.target.value
                    .replace(/\D/g, "")
                    .slice(0, 12),
                )
              }
              className={formStyles.input}
            />
          </FormField>

          <FormField
            label="Full name"
            htmlFor="full_name"
            required
          >
            <input
              id="full_name"
              required
              minLength={2}
              maxLength={150}
              value={form.full_name}
              onChange={(event) =>
                update("full_name", event.target.value)
              }
              className={formStyles.input}
            />
          </FormField>

          <FormField
            label="Date of birth"
            htmlFor="date_of_birth"
            required
          >
            <input
              id="date_of_birth"
              type="date"
              required
              max={todayDate()}
              value={form.date_of_birth}
              onChange={(event) =>
                update(
                  "date_of_birth",
                  event.target.value,
                )
              }
              className={formStyles.input}
            />
          </FormField>

          <FormField
            label="Gender"
            htmlFor="gender"
          >
            <select
              id="gender"
              value={form.gender}
              onChange={(event) =>
                update("gender", event.target.value)
              }
              className={formStyles.input}
            >
              <option value="">
                Not specified
              </option>

              <option value="male">Male</option>
              <option value="female">Female</option>
              <option value="other">Other</option>
            </select>
          </FormField>

          <FormField
            label="Blood group"
            htmlFor="blood_group"
          >
            <select
              id="blood_group"
              value={form.blood_group}
              onChange={(event) =>
                update(
                  "blood_group",
                  event.target.value,
                )
              }
              className={formStyles.input}
            >
              <option value="">
                Not recorded
              </option>

              {bloodGroups.map((group) => (
                <option
                  key={group}
                  value={group}
                >
                  {group}
                </option>
              ))}
            </select>
          </FormField>
        </div>
      </fieldset>

      <fieldset
        disabled={submitting}
        className={`${formStyles.card} space-y-5`}
      >
        <h2 className="border-b pb-4 font-semibold">
          Contact and address
        </h2>

        <div className="grid gap-5 md:grid-cols-2">

          <FormField
            label="Fictional phone number"
            htmlFor="phone_number"
          >
            <input
              id="phone_number"
              type="tel"
              pattern="[0-9]{10}"
              maxLength={10}
              value={form.phone_number}
              onChange={(event) =>
                update(
                  "phone_number",
                  event.target.value
                    .replace(/\D/g, "")
                    .slice(0, 10),
                )
              }
              className={formStyles.input}
            />
          </FormField>

          <FormField
            label="Fictional email"
            htmlFor="email"
            hint="Use the @example.test domain."
          >
            <input
              id="email"
              type="email"
              maxLength={254}
              placeholder="patient@example.test"
              value={form.email}
              onChange={(event) =>
                update("email", event.target.value)
              }
              className={formStyles.input}
            />
          </FormField>

          <div className="md:col-span-2">
            <FormField
              label="Address"
              htmlFor="address"
            >
              <textarea
                id="address"
                rows={3}
                maxLength={500}
                value={form.address}
                onChange={(event) =>
                  update("address", event.target.value)
                }
                className={formStyles.input}
              />
            </FormField>
          </div>

          <FormField
            label="City"
            htmlFor="city"
          >
            <input
              id="city"
              maxLength={100}
              value={form.city}
              onChange={(event) =>
                update("city", event.target.value)
              }
              className={formStyles.input}
            />
          </FormField>

          <FormField
            label="State"
            htmlFor="state"
          >
            <input
              id="state"
              maxLength={100}
              value={form.state}
              onChange={(event) =>
                update("state", event.target.value)
              }
              className={formStyles.input}
            />
          </FormField>

          <FormField
            label="Postal code"
            htmlFor="postal_code"
          >
            <input
              id="postal_code"
              maxLength={10}
              value={form.postal_code}
              onChange={(event) =>
                update(
                  "postal_code",
                  event.target.value,
                )
              }
              className={formStyles.input}
            />
          </FormField>
        </div>
      </fieldset>

      <fieldset
        disabled={submitting}
        className={`${formStyles.card} space-y-5`}
      >
        <h2 className="border-b pb-4 font-semibold">
          Emergency contact
        </h2>

        <div className="grid gap-5 md:grid-cols-2">

          <FormField
            label="Contact name"
            htmlFor="emergency_contact_name"
          >
            <input
              id="emergency_contact_name"
              maxLength={150}
              value={form.emergency_contact_name}
              onChange={(event) =>
                update(
                  "emergency_contact_name",
                  event.target.value,
                )
              }
              className={formStyles.input}
            />
          </FormField>

          <FormField
            label="Contact phone"
            htmlFor="emergency_contact_phone"
          >
            <input
              id="emergency_contact_phone"
              type="tel"
              pattern="[0-9]{10}"
              maxLength={10}
              value={form.emergency_contact_phone}
              onChange={(event) =>
                update(
                  "emergency_contact_phone",
                  event.target.value
                    .replace(/\D/g, "")
                    .slice(0, 10),
                )
              }
              className={formStyles.input}
            />
          </FormField>
        </div>
      </fieldset>

      <section className={formStyles.card}>

        <label className="flex items-start gap-3 text-sm">
          <input
            type="checkbox"
            required
            disabled={submitting}
            checked={confirmed}
            onChange={(event) =>
              setConfirmed(event.target.checked)
            }
            className="mt-1 size-4 accent-teal-700"
          />

          <span>
            I confirm that all information entered
            is fictional and intended exclusively
            for academic demonstration.
          </span>
        </label>

        <div className="mt-6 flex flex-wrap gap-3">

          <button
            type="submit"
            disabled={submitting || !confirmed}
            className={formStyles.primaryButton}
          >
            {submitting ? (
              <LoaderCircle className="size-4 animate-spin" />
            ) : (
              <UserRoundPlus className="size-4" />
            )}

            {submitting
              ? "Registering patient..."
              : "Register patient"}
          </button>

          <button
            type="button"
            disabled={submitting}
            onClick={resetForm}
            className={formStyles.secondaryButton}
          >
            Clear form
          </button>
        </div>
      </section>
    </form>
  )
}


export default function RegisterPatient() {
  const { hospitalId } = useDoctor()

  return (
    <div className="space-y-6">

      <div>
        <h1 className="text-2xl font-bold tracking-tight">
          Register patient
        </h1>

        <p className="mt-1 text-sm text-slate-500">
          Create a new fictional patient identity
          within the continuity system.
        </p>
      </div>

      <RequireHospital>
        {hospitalId !== null && (
          <RegistrationContent
            key={hospitalId}
            hospitalId={hospitalId}
          />
        )}
      </RequireHospital>
    </div>
  )
}
