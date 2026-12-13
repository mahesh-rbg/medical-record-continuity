
import { useEffect, useState } from "react"
import { getApiError } from "@/api/client"

interface DataState<T> {
  data: T | null
  loading: boolean
  error: string | null
}

export function usePatientData<T>(
  fetcher: (signal: AbortSignal) => Promise<T>,
) {
  const [revision, setRevision] = useState(0)

  const [state, setState] = useState<DataState<T>>({
    data: null,
    loading: true,
    error: null,
  })

  useEffect(() => {
    const controller = new AbortController()

    async function load() {
      setState({
        data: null,
        loading: true,
        error: null,
      })

      try {
        const data = await fetcher(
          controller.signal,
        )

        if (!controller.signal.aborted) {
          setState({
            data,
            loading: false,
            error: null,
          })
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          setState({
            data: null,
            loading: false,
            error: getApiError(error),
          })
        }
      }
    }

    void load()

    return () => controller.abort()
  }, [fetcher, revision])

  return {
    ...state,
    reload: () => setRevision(
      (previous) => previous + 1,
    ),
  }
}
