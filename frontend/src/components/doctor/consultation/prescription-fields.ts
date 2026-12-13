import type {
  PrescriptionItemRequest,
  CreatePrescriptionRequest,
} from "@/types/clinical"

export interface MedicineFormValues {
  medicine_name: string
  generic_name: string
  strength: string
  dosage_form: string
  dose: string
  frequency: string
  route: string
  duration_days: string
  quantity: string
  quantity_unit: string
  start_date: string
  end_date: string
  instructions: string
}

export const MEDICINE_FIELDS: Array<{
  key: keyof MedicineFormValues
  label: string
  required?: boolean
  type?: "text" | "number" | "date"
}> = [
  { key: "medicine_name", label: "Medicine name", required: true },
  { key: "generic_name", label: "Generic name" },
  { key: "strength", label: "Strength" },
  { key: "dosage_form", label: "Dosage form" },
  { key: "dose", label: "Dose", required: true },
  { key: "frequency", label: "Frequency", required: true },
  { key: "route", label: "Route", required: true },
  { key: "duration_days", label: "Duration in days", type: "number" },
  { key: "quantity", label: "Quantity", type: "number" },
  { key: "quantity_unit", label: "Quantity unit" },
  { key: "start_date", label: "Start date", type: "date" },
  { key: "end_date", label: "End date", type: "date" },
  { key: "instructions", label: "Medicine instructions" },
]

export function emptyMedicine(): MedicineFormValues {
  return {
    medicine_name: "",
    generic_name: "",
    strength: "",
    dosage_form: "",
    dose: "",
    frequency: "",
    route: "",
    duration_days: "",
    quantity: "",
    quantity_unit: "",
    start_date: "",
    end_date: "",
    instructions: "",
  }
}

export function medicineToForm(
  item: PrescriptionItemRequest,
): MedicineFormValues {
  const result = emptyMedicine()

  for (const field of MEDICINE_FIELDS) {
    const value = item[field.key]

    result[field.key] =
      value === null || value === undefined
        ? ""
        : String(value)
  }

  return result
}

function optional(value: string): string | null {
  return value.trim() || null
}

function positiveInteger(
  value: string,
  label: string,
): number | null {

  if (!value.trim()) return null

  const number = Number(value)

  if (
    !Number.isSafeInteger(number) ||
    number <= 0 ||
    number > 2147483647
  ) {
    throw new Error(
      `${label} must be a positive whole number.`,
    )
  }

  return number
}

export function buildPrescriptionPayload(
  medicines: MedicineFormValues[],
  instructions: string,
): CreatePrescriptionRequest {

  if (medicines.length < 1 || medicines.length > 50) {
    throw new Error(
      "A prescription must contain 1 to 50 medicines.",
    )
  }

  const items = medicines.map((item, index) => {

    const prefix = `Medicine ${index + 1}`

    if (
      !item.medicine_name.trim() ||
      !item.dose.trim() ||
      !item.frequency.trim() ||
      !item.route.trim()
    ) {
      throw new Error(
        `${prefix}: name, dose, frequency and route are required.`,
      )
    }

    if (item.medicine_name.trim().length > 200) {
      throw new Error(
        `${prefix}: medicine name is too long.`,
      )
    }

    const duration = positiveInteger(
      item.duration_days,
      `${prefix} duration`,
    )

    const quantity = positiveInteger(
      item.quantity,
      `${prefix} quantity`,
    )

    const quantityUnit = optional(item.quantity_unit)

    if (
      (quantity === null) !== (quantityUnit === null)
    ) {
      throw new Error(
        `${prefix}: quantity and quantity unit must be supplied together.`,
      )
    }

    if (
      item.start_date &&
      item.end_date &&
      item.end_date < item.start_date
    ) {
      throw new Error(
        `${prefix}: end date cannot precede start date.`,
      )
    }

    return {
      medicine_name: item.medicine_name.trim(),
      generic_name: optional(item.generic_name),
      strength: optional(item.strength),
      dosage_form: optional(item.dosage_form),
      dose: item.dose.trim(),
      frequency: item.frequency.trim(),
      route: item.route.trim(),
      duration_days: duration,
      quantity,
      quantity_unit: quantityUnit,
      start_date: optional(item.start_date),
      end_date: optional(item.end_date),
      instructions: optional(item.instructions),
    }
  })

  return {
    general_instructions: optional(instructions),
    items,
  }
}
