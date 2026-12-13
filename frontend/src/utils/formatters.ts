
export function formatDateTime(
  value: string | null | undefined,
): string {
  if (!value) return "Not available"

  const normalized = /(?:Z|[+-]\d{2}:\d{2})$/i.test(value)
    ? value
    : `${value}Z`

  const date = new Date(normalized)

  if (Number.isNaN(date.getTime())) {
    return "Invalid date"
  }

  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date)
}

export function formatDate(
  value: string | null | undefined,
): string {
  if (!value) return "Not available"

  const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(value)

  const normalized = dateOnly
    ? `${value}T00:00:00Z`
    : /(?:Z|[+-]\d{2}:\d{2})$/i.test(value)
      ? value
      : `${value}Z`

  const date = new Date(normalized)

  if (Number.isNaN(date.getTime())) {
    return "Invalid date"
  }

  return new Intl.DateTimeFormat("en-IN", {
    dateStyle: "medium",
    ...(dateOnly ? { timeZone: "UTC" } : {}),
  }).format(date)
}

export function formatLabel(
  value: string | null | undefined,
): string {
  if (!value) return "Not available"

  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase(),
    )
}

export function formatMeasurement(
  value: number | null | undefined,
  unit = "",
): string {
  if (value === null || value === undefined) {
    return "Not measured"
  }

  return `${value}${unit ? ` ${unit}` : ""}`
}

export function formatText(
  value: string | null | undefined,
): string {
  return value?.trim() || "Not recorded"
}
