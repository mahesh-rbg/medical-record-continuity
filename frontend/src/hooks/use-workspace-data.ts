
import {
  useEffect,
  useState,
  useCallback,
} from "react"

import axios from "axios"

import { getApiError } from "@/api/client"

interface RequestState<T> {
  requestKey: string
  data: T | null
  loading: boolean
  error: string | null
  accessDenied: boolean
}

export function useWorkspaceData<T>(
  requestKey: string,
  fetcher: (signal: AbortSignal) => Promise<T>,
) {
  const [revision, setRevision] = useState(0)

  const [state, setState] = useState<RequestState<T>>({
    requestKey: "",
    data: null,
    loading: true,
    error: null,
    accessDenied: false,
  })

  const key = `${requestKey}:${revision}`

  useEffect(() => {
    const controller = new AbortController()

    async function load() {
      try {
        const data = await fetcher(controller.signal)

        if (controller.signal.aborted) return

        setState({
          requestKey: key,
          data,
          loading: false,
          error: null,
          accessDenied: false,
        })
      } catch (error) {
        if (controller.signal.aborted) return

        const status = axios.isAxiosError(error)
          ? error.response?.status
          : undefined

        setState({
          requestKey: key,
          data: null,
          loading: false,
          error: getApiError(error),
          accessDenied: status === 401 || status === 403,
        })
      }
    }

    void load()

    return () => controller.abort()
  }, [key, fetcher])

  const reload = useCallback(() => {
    setRevision((previous) => previous + 1)
  }, [])

  if (state.requestKey !== key) {
    return {
      data: null,
      loading: true,
      error: null,
      accessDenied: false,
      reload,
    }
  }

  return {
    ...state,
    reload,
  }
}
