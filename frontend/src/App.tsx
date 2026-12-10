
import { HeartPulse } from 'lucide-react'

function App() {
  return (
    <main className="min-h-screen bg-slate-100 flex items-center justify-center p-6">
      <div className="max-w-xl w-full rounded-2xl bg-white p-10 shadow-lg text-center">

        <HeartPulse className="mx-auto mb-5 h-16 w-16 text-blue-600" />

        <h1 className="text-3xl font-bold text-slate-900">
          Medical Record Continuity System
        </h1>

        <p className="mt-4 text-slate-600">
          Patient Referral and Healthcare Management
        </p>

        <div className="mt-6 rounded-lg bg-green-100 p-4 text-green-700">
          Frontend and Tailwind CSS are working successfully!
        </div>

        <div className="mt-6 grid grid-cols-2 gap-4">
          <button className="rounded-lg bg-blue-600 px-4 py-3 font-medium text-white">
            Patient Login
          </button>

          <button className="rounded-lg bg-emerald-600 px-4 py-3 font-medium text-white">
            Doctor Login
          </button>
        </div>

      </div>
    </main>
  )
}

export default App
