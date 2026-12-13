import {
  useEffect,
  useRef,
  useState,
} from "react"

import axios from "axios"

import { getApiError } from "@/api/client"


export function useClinicalMutation(
  onAccessDenied: () => void,
) {

  const [saving, setSaving] = useState(false)

  const [error, setError] =
    useState<string | null>(null)

  const [success, setSuccess] =
    useState<string | null>(null)

  const activeRequest =
    useRef<AbortController | null>(null)

  useEffect(() => {

    return () => {
      activeRequest.current?.abort()
      activeRequest.current = null
    }

  }, [])


  function clearMessages() {
    setError(null)
    setSuccess(null)
  }


  async function execute<T>(
    operation: (signal: AbortSignal) => Promise<T>,
    successMessage: string,
    onSuccess?: (result: T) => void,
  ): Promise<boolean> {

    if (activeRequest.current) return false

    const controller = new AbortController()

    activeRequest.current = controller

    setSaving(true)
    clearMessages()

    try {

      const result = await operation(
        controller.signal,
      )

      if (controller.signal.aborted) {
        return false
      }

      setSuccess(successMessage)

      onSuccess?.(result)

      return true

    } catch (error) {

      if (controller.signal.aborted) {
        return false
      }

      const status = axios.isAxiosError(error)
        ? error.response?.status
        : undefined

      if (status === 401 || status === 403) {

        onAccessDenied()

        return false
      }

      if (
        axios.isAxiosError(error) &&
        !error.response
      ) {

        setError(
          "The server response could not be confirmed. " +
          "Refresh the clinical data before retrying.",
        )

      } else {

        setError(getApiError(error))
      }

      return false

    } finally {

      if (
        activeRequest.current === controller
      ) {

        activeRequest.current = null

        if (!controller.signal.aborted) {
          setSaving(false)
        }
      }
    }
  }


  return {
    saving,
    error,
    success,
    setError,
    clearMessages,
    execute,
  }
}