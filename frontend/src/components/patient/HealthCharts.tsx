
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

import type { HealthTrendPoint } from "@/types/patient"

import {
  formatDate,
  formatDateTime,
} from "@/utils/formatters"

import { EmptyState } from "@/components/shared/EmptyState"

type MeasurementKey = Exclude<
  keyof HealthTrendPoint,
  "measured_at"
>

interface ChartSeries {
  key: MeasurementKey
  label: string
  color: string
}

interface MeasurementChartProps {
  title: string
  unit: string
  points: HealthTrendPoint[]
  series: ChartSeries[]
}

function MeasurementChart({
  title,
  unit,
  points,
  series,
}: MeasurementChartProps) {
  const hasMeasurements = points.some((point) =>
    series.some((item) => point[item.key] !== null),
  )

  return (
    <section className="min-w-0 rounded-xl border bg-white p-5 shadow-sm">
      <h3 className="font-semibold text-slate-900">
        {title}
      </h3>

      <p className="mb-5 text-xs text-slate-500">
        Recorded measurements ({unit})
      </p>

      {!hasMeasurements ? (
        <EmptyState
          title="No measurements"
          message="No values have been recorded for this measurement."
        />
      ) : (
        <div className="h-64 w-full min-w-0">
          <ResponsiveContainer
            width="100%"
            height="100%"
          >
            <LineChart
              data={points}
              margin={{
                top: 10,
                right: 15,
                left: 0,
                bottom: 5,
              }}
            >
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="#e2e8f0"
                vertical={false}
              />

              <XAxis
                dataKey="measured_at"
                tickFormatter={formatDate}
                tick={{ fontSize: 10 }}
                minTickGap={24}
              />

              <YAxis
                tick={{ fontSize: 11 }}
                width={45}
              />

              <Tooltip
                labelFormatter={(value) =>
                  formatDateTime(String(value))
                }
                contentStyle={{
                  borderRadius: "12px",
                  fontSize: "12px",
                  borderColor: "#e2e8f0",
                }}
              />

              <Legend
                wrapperStyle={{
                  fontSize: "12px",
                }}
              />

              {series.map((item) => (
                <Line
                  key={item.key}
                  type="linear"
                  dataKey={item.key}
                  name={item.label}
                  stroke={item.color}
                  strokeWidth={2}
                  dot={{ r: 4 }}
                  activeDot={{ r: 6 }}
                  connectNulls={false}
                  isAnimationActive={false}
                  unit={` ${unit}`}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </section>
  )
}

export function HealthCharts({
  points,
  expanded = false,
}: {
  points: HealthTrendPoint[]
  expanded?: boolean
}) {
  if (points.length === 0) {
    return (
      <EmptyState
        title="No health measurements"
        message="Health trends will appear after your doctor records vital signs."
      />
    )
  }

  return (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
      <MeasurementChart
        title="Blood pressure"
        unit="mmHg"
        points={points}
        series={[
          {
            key: "systolic_bp",
            label: "Systolic",
            color: "#0d9488",
          },
          {
            key: "diastolic_bp",
            label: "Diastolic",
            color: "#6366f1",
          },
        ]}
      />

      <MeasurementChart
        title="Weight history"
        unit="kg"
        points={points}
        series={[
          {
            key: "weight_kg",
            label: "Weight",
            color: "#0d9488",
          },
        ]}
      />

      <MeasurementChart
        title="Pulse rate"
        unit="bpm"
        points={points}
        series={[
          {
            key: "pulse_rate",
            label: "Pulse",
            color: "#e11d48",
          },
        ]}
      />

      <MeasurementChart
        title="Oxygen saturation"
        unit="%"
        points={points}
        series={[
          {
            key: "spo2_percent",
            label: "SpO₂",
            color: "#2563eb",
          },
        ]}
      />

      {expanded && (
        <>
          <MeasurementChart
            title="Body temperature"
            unit="°C"
            points={points}
            series={[
              {
                key: "temperature_c",
                label: "Temperature",
                color: "#ea580c",
              },
            ]}
          />

          <MeasurementChart
            title="Body mass index"
            unit="kg/m²"
            points={points}
            series={[
              {
                key: "bmi",
                label: "BMI",
                color: "#7c3aed",
              },
            ]}
          />

          <MeasurementChart
            title="Blood glucose"
            unit="mg/dL"
            points={points}
            series={[
              {
                key: "blood_glucose_mg_dl",
                label: "Blood glucose",
                color: "#0891b2",
              },
            ]}
          />

          <MeasurementChart
            title="Respiratory rate"
            unit="breaths/min"
            points={points}
            series={[
              {
                key: "respiratory_rate",
                label: "Respiration",
                color: "#16a34a",
              },
            ]}
          />
        </>
      )}
    </div>
  )
}
