import { useState } from "react"

import type {
  ClinicalPrescriptionResponse,
  CreatePrescriptionRequest,
} from "@/types/clinical"

import {
  ClinicalButton,
  ClinicalInput,
} from "./ClinicalFormControls"

import {
  MEDICINE_FIELDS,
  emptyMedicine,
  medicineToForm,
  buildPrescriptionPayload,
} from "./prescription-fields"

import type {
  MedicineFormValues,
} from "./prescription-fields"

interface Props {
  prescription?: ClinicalPrescriptionResponse
  saving: boolean
  onSubmit: (payload: CreatePrescriptionRequest) => void
  onCancel: () => void
}

export function PrescriptionForm({
  prescription,
  saving,
  onSubmit,
  onCancel,
}: Props) {

  const [medicines, setMedicines] = useState<
    MedicineFormValues[]
  >(() =>
    prescription?.items.map(medicineToForm) ??
    [emptyMedicine()],
  )

  const [instructions, setInstructions] = useState(
    prescription?.general_instructions ?? "",
  )

  const [error, setError] = useState<string | null>(null)

  function updateMedicine(
    index: number,
    key: keyof MedicineFormValues,
    value: string,
  ) {
    setMedicines((previous) =>
      previous.map((item, position) =>
        position === index
          ? { ...item, [key]: value }
          : item,
      ),
    )
  }

  return (
    <form
      className="space-y-5 rounded-xl border bg-card p-5"
      onSubmit={(event) => {
        event.preventDefault()

        if (saving) return

        setError(null)

        try {
          onSubmit(
            buildPrescriptionPayload(
              medicines,
              instructions,
            ),
          )
        } catch (error) {
          setError(
            error instanceof Error
              ? error.message
              : "Invalid prescription.",
          )
        }
      }}
    >
      <h2 className="text-lg font-semibold">
        {prescription
          ? "Edit draft prescription"
          : "Create draft prescription"}
      </h2>

      <p className="text-sm text-muted-foreground">
        Enter fictional academic medication data only.
        Saving a draft does not issue a prescription.
      </p>

      <fieldset
        disabled={saving}
        className="space-y-5"
      >
        {medicines.map((medicine, index) => (
          <section
            key={index}
            className="space-y-4 rounded-lg border p-4"
          >
            <div className="flex items-center justify-between gap-3">
              <h3 className="font-medium">
                Medicine {index + 1}
              </h3>

              <ClinicalButton
                disabled={medicines.length === 1}
                onClick={() =>
                  setMedicines((previous) =>
                    previous.filter(
                      (_, position) => position !== index,
                    ),
                  )
                }
              >
                Remove
              </ClinicalButton>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {MEDICINE_FIELDS.map((field) => (
                <ClinicalInput
                  key={field.key}
                  label={field.label}
                  value={medicine[field.key]}
                  required={field.required}
                  type={field.type}
                  multiline={field.key === "instructions"}
                  onChange={(value) =>
                    updateMedicine(
                      index,
                      field.key,
                      value,
                    )
                  }
                />
              ))}
            </div>
          </section>
        ))}

        <ClinicalButton
          disabled={medicines.length >= 50}
          onClick={() =>
            setMedicines((previous) => [
              ...previous,
              emptyMedicine(),
            ])
          }
        >
          Add medicine
        </ClinicalButton>

        <ClinicalInput
          label="General instructions"
          value={instructions}
          onChange={setInstructions}
          multiline
        />

        {error && (
          <p
            role="alert"
            className="text-sm text-red-600"
          >
            {error}
          </p>
        )}

        <div className="flex flex-wrap gap-3">
          <ClinicalButton type="submit" primary>
            {saving ? "Saving..." : "Save draft"}
          </ClinicalButton>

          <ClinicalButton onClick={onCancel}>
            Close form
          </ClinicalButton>
        </div>
      </fieldset>
    </form>
  )
}
