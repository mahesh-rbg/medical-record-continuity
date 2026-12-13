import {
  useCallback,
  useEffect,
  useState,
} from "react"

import axios from "axios"

import { clinicalApi } from "@/api/clinical"

import {
  useWorkspaceData,
} from "@/hooks/use-workspace-data"

import {
  MEDICAL_RECORD_FIELDS,
} from "@/components/doctor/consultation/medical-record-fields"
import {
  formatDateTime,
  formatLabel,
} from "@/utils/formatters"

import type {
  ClinicalVisitResponse,
  RecordVersionResponse,
} from "@/types/clinical"

interface Props {
  grantId: number
  visit: ClinicalVisitResponse
  onAccessDenied: () => void
}

const PAGE_SIZE = 10

export function ConsultationRecordVersions({
  grantId,
  visit,
  onAccessDenied,
}: Props) {

  const [page, setPage] = useState(0)

  const [selectedVersion, setSelectedVersion] =
    useState<number | null>(null)

  const fetcher = useCallback(
    async (signal: AbortSignal) => {

      try {

        return await clinicalApi.getRecordVersions(
          grantId,
          visit.visit_code,
          {
            offset: page * PAGE_SIZE,
            limit: PAGE_SIZE,
          },
          signal,
        )

      } catch (error) {

        if (
          axios.isAxiosError(error) &&
          error.response?.status === 404
        ) {
          return []
        }

        throw error
      }
    },
    [grantId, visit.visit_code, page],
  )

  const {
    data,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:${visit.visit_code}:versions:${page}`,
    fetcher,
  )

  useEffect(() => {

    if (accessDenied) {
      onAccessDenied()
    }

  }, [accessDenied, onAccessDenied])

  if (accessDenied) return null

  const versions = data ?? []

  function changePage(nextPage: number) {

    setSelectedVersion(null)
    setPage(nextPage)
  }

  return (
    <div className="space-y-5">

      <section className="space-y-4 rounded-xl border bg-card p-5">

        <div className="flex flex-wrap items-center justify-between gap-3">

          <div>
            <h2 className="text-lg font-semibold">
              Medical record version history
            </h2>

            <p className="mt-1 text-sm text-muted-foreground">
              Review previous clinical documentation
              and recorded reasons for changes.
            </p>
          </div>

          <button
            type="button"
            onClick={() => {
              setSelectedVersion(null)
              reload()
            }}
            disabled={loading}
            className="rounded-lg border px-4 py-2 text-sm disabled:opacity-50"
          >
            Refresh history
          </button>

        </div>

        {loading && (
          <p role="status" className="text-sm">
            Loading version history...
          </p>
        )}

        {error && (
          <div
            role="alert"
            className="space-y-3 rounded-lg border border-red-500/30 p-4"
          >
            <p className="text-sm text-red-600">
              {error}
            </p>

            <button
              type="button"
              onClick={reload}
              className="rounded-lg border px-4 py-2 text-sm"
            >
              Retry
            </button>
          </div>
        )}

        {!loading && !error && versions.length === 0 && (
          <div className="rounded-lg bg-muted p-4 text-sm text-muted-foreground">
            {page === 0
              ? "No version snapshots are available. Older seeded records may not contain historical snapshots."
              : "No additional versions are available."}
          </div>
        )}

        {!loading && !error && (
          <div className="space-y-3">

            {versions.map((version) => (
              <VersionCard
                key={version.version_number}
                version={version}
                selected={
                  selectedVersion === version.version_number
                }
                onSelect={() =>
                  setSelectedVersion(
                    selectedVersion === version.version_number
                      ? null
                      : version.version_number,
                  )
                }
              />
            ))}

          </div>
        )}

        <div className="flex items-center justify-between gap-3">

          <button
            type="button"
            disabled={page === 0 || loading}
            onClick={() => changePage(page - 1)}
            className="rounded-lg border px-4 py-2 text-sm disabled:opacity-40"
          >
            Previous
          </button>

          <span className="text-sm text-muted-foreground">
            Page {page + 1}
          </span>

          <button
            type="button"
            disabled={
              loading ||
              Boolean(error) ||
              versions.length < PAGE_SIZE
            }
            onClick={() => changePage(page + 1)}
            className="rounded-lg border px-4 py-2 text-sm disabled:opacity-40"
          >
            Next
          </button>

        </div>

      </section>

      {selectedVersion !== null && !loading && !error && (
        <VersionSnapshot
          key={selectedVersion}
          grantId={grantId}
          visitCode={visit.visit_code}
          versionNumber={selectedVersion}
          onAccessDenied={onAccessDenied}
          onClose={() => setSelectedVersion(null)}
        />
      )}

      <p className="rounded-lg border p-4 text-xs text-muted-foreground">
        Version snapshots are read-only. Checksum
        validation detects a mismatch between a stored
        snapshot and its recorded checksum, but does
        not establish tamper-proof storage.
      </p>

    </div>
  )
}

function VersionCard({
  version,
  selected,
  onSelect,
}: {
  version: RecordVersionResponse
  selected: boolean
  onSelect: () => void
}) {

  return (
    <article className="space-y-3 rounded-lg border p-4">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <div>
          <h3 className="font-semibold">
            Version {version.version_number}
          </h3>

          <p className="text-sm text-muted-foreground">
            {formatLabel(version.change_type)}
            {" · "}
            {formatDateTime(version.created_at)}
          </p>
        </div>

        <button
          type="button"
          onClick={onSelect}
          aria-expanded={selected}
          className="rounded-lg border px-3 py-2 text-sm"
        >
          {selected ? "Close snapshot" : "View snapshot"}
        </button>

      </div>

      <div>
        <p className="text-xs text-muted-foreground">
          Changed by
        </p>
        <p className="text-sm">
          {version.changed_by_doctor_name}
          {" "}
          ({version.changed_by_doctor_code})
        </p>
      </div>

      <div>
        <p className="text-xs text-muted-foreground">
          Change reason
        </p>
        <p className="whitespace-pre-wrap break-words text-sm">
          {version.change_reason}
        </p>
      </div>

      <p
        className={
          version.checksum_valid
            ? "text-xs text-green-600"
            : "text-xs font-medium text-red-600"
        }
      >
        {version.checksum_valid
          ? "Checksum valid"
          : "Warning: snapshot checksum mismatch"}
      </p>

    </article>
  )
}

function VersionSnapshot({
  grantId,
  visitCode,
  versionNumber,
  onAccessDenied,
  onClose,
}: {
  grantId: number
  visitCode: string
  versionNumber: number
  onAccessDenied: () => void
  onClose: () => void
}) {

  const fetcher = useCallback(
    (signal: AbortSignal) =>
      clinicalApi.getRecordVersion(
        grantId,
        visitCode,
        versionNumber,
        signal,
      ),
    [grantId, visitCode, versionNumber],
  )

  const {
    data: version,
    loading,
    error,
    accessDenied,
    reload,
  } = useWorkspaceData(
    `${grantId}:${visitCode}:version:${versionNumber}`,
    fetcher,
  )

  useEffect(() => {

    if (accessDenied) {
      onAccessDenied()
    }

  }, [accessDenied, onAccessDenied])

  if (accessDenied) return null

  return (
    <section className="space-y-5 rounded-xl border bg-card p-5">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <h2 className="text-lg font-semibold">
          Version {versionNumber} snapshot
        </h2>

        <button
          type="button"
          onClick={onClose}
          className="rounded-lg border px-4 py-2 text-sm"
        >
          Close
        </button>

      </div>

      {loading && (
        <p role="status" className="text-sm">
          Loading snapshot...
        </p>
      )}

      {error && (
        <div role="alert" className="space-y-3">

          <p className="text-sm text-red-600">
            {error}
          </p>

          <button
            type="button"
            onClick={reload}
            className="rounded-lg border px-4 py-2 text-sm"
          >
            Retry
          </button>

        </div>
      )}

      {!loading && !error && version && (
        <>

          {!version.checksum_valid && (
            <div
              role="alert"
              className="rounded-lg border border-red-500/30 p-4 text-sm text-red-600"
            >
              Snapshot integrity validation failed.
              Do not rely on this snapshot as verified
              historical clinical documentation.
            </div>
          )}

          <dl className="grid gap-4 sm:grid-cols-2">

            <div>
              <dt className="text-xs text-muted-foreground">
                Record code
              </dt>
              <dd className="break-all text-sm">
                {version.record_code}
              </dd>
            </div>

            <div>
              <dt className="text-xs text-muted-foreground">
                Change type
              </dt>
              <dd className="text-sm">
                {formatLabel(version.change_type)}
              </dd>
            </div>

            <div>
              <dt className="text-xs text-muted-foreground">
                Created at
              </dt>
              <dd className="text-sm">
                {formatDateTime(version.created_at)}
              </dd>
            </div>

            <div>
              <dt className="text-xs text-muted-foreground">
                Snapshot status
              </dt>
              <dd className="text-sm">
                {typeof version.snapshot_data.status === "string"
                  ? formatLabel(version.snapshot_data.status)
                  : "Not recorded"}
              </dd>
            </div>

          </dl>

          <dl className="grid gap-4 lg:grid-cols-2">

            {MEDICAL_RECORD_FIELDS.map((field) => {

              const value =
                version.snapshot_data[field.key]

              return (
                <div
                  key={field.key}
                  className="min-w-0 rounded-lg border p-4"
                >
                  <dt className="mb-2 text-xs font-medium text-muted-foreground">
                    {field.label}
                  </dt>

                  <dd className="whitespace-pre-wrap break-words text-sm">
                    {typeof value === "string" && value.trim()
                      ? value
                      : "Not recorded"}
                  </dd>
                </div>
              )
            })}

          </dl>

          <div className="space-y-2 rounded-lg border p-4">

            <p className="text-xs font-medium text-muted-foreground">
              SHA-256 snapshot checksum
            </p>

            <p className="break-all font-mono text-xs">
              {version.snapshot_checksum}
            </p>

          </div>

        </>
      )}

    </section>
  )
}