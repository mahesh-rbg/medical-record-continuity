
export function getExpiryTimestamp(
  expiresAt: string,
): number {

  const hasTimezone =
    /(?:Z|[+-]\d{2}:\d{2})$/i.test(
      expiresAt,
    )

  const normalized =
    hasTimezone
      ? expiresAt
      : `${expiresAt}Z`

  return Date.parse(normalized)
}


export function getRemainingSeconds(
  expiresAt: string,
  now = Date.now(),
): number {

  const timestamp =
    getExpiryTimestamp(expiresAt)

  if (!Number.isFinite(timestamp)) {
    return 0
  }

  return Math.max(
    0,
    Math.ceil(
      (timestamp - now) / 1000,
    ),
  )
}


export function formatRemainingTime(
  seconds: number,
): string {

  const total = Number.isFinite(seconds)
    ? Math.max(0, Math.floor(seconds))
    : 0

  const hours =
    Math.floor(total / 3600)

  const minutes =
    Math.floor((total % 3600) / 60)

  const remainingSeconds =
    total % 60

  const pad = (value: number) =>
    String(value).padStart(2, "0")

  if (hours > 0) {
    return (
      `${pad(hours)}:` +
      `${pad(minutes)}:` +
      `${pad(remainingSeconds)}`
    )
  }

  return (
    `${pad(minutes)}:` +
    `${pad(remainingSeconds)}`
  )
}
