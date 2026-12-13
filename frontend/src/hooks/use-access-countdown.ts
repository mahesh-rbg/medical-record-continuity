
import {
  useEffect,
  useState,
} from "react"

import {
  getRemainingSeconds,
  formatRemainingTime,
} from "@/utils/access-expiry"


export function useAccessCountdown(
  expiresAt: string | null,
) {

  const [now, setNow] = useState(
    () => Date.now(),
  )

  useEffect(() => {

    const interval =
      window.setInterval(
        () => setNow(Date.now()),
        1000,
      )

    return () => {
      window.clearInterval(interval)
    }

  }, [])

  const remainingSeconds =
    expiresAt
      ? getRemainingSeconds(
          expiresAt,
          now,
        )
      : 0

  return {
    remainingSeconds,

    formattedTime:
      formatRemainingTime(
        remainingSeconds,
      ),

    isExpired:
      remainingSeconds <= 0,

    isExpiringSoon:
      remainingSeconds > 0 &&
      remainingSeconds <= 300,
  }
}
