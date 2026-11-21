import { useEffect, useState } from 'react'
import { api } from '../services/api.js'
import Card from '../components/ui/Card.jsx'
import { kes } from '../utils/format.js'

export default function Payments() {
  const [data, setData] = useState({ upcoming: [], history: [], claims: [] })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(null)
  const [notice, setNotice] = useState('')

  const load = async () => {
    setError('')
    try { setData(await api('/api/payments')) }
    catch (err) { setError(err.message) }
  }
  useEffect(() => { load() }, [])

  const run = async (payment, action) => {
    setBusy(payment.id)
    setNotice('')
    try {
      await api(`/api/payments/${payment.id}/${action}`, { method: action === 'cancel' ? 'POST' : 'POST' })
      setNotice(action === 'record' ? `Payment to ${payment.party_name} processed.` : `Payment to ${payment.party_name} cancelled.`)
      await load()
    } catch (err) { setError(err.message) }
    finally { setBusy(null) }
  }

  return (
    <div className="mx-auto max-w-xl space-y-4">
      <h1 className="font-display text-2xl font-semibold">Payments</h1>
      {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-bad">{error}</p>}
      {notice && <p className="rounded-lg border border-sage-200 bg-forest-50 px-3 py-2 text-sm text-forest-800">{notice}</p>}
      <section>
        <h2 className="mb-2 text-sm font-semibold">Upcoming</h2>
        <div className="space-y-2">
          {data.upcoming.map((payment) => (
            <Card key={payment.id} className="p-4">
              <div className="flex items-start justify-between gap-3">
                <div><p className="font-semibold">{payment.party_name}</p><p className="text-xs text-mute">{payment.purpose || payment.status_label} - {payment.when_label}</p></div>
                <p className="font-semibold">{kes(payment.amount)}</p>
              </div>
              <div className="mt-3 flex gap-2">
                <button disabled={busy === payment.id} onClick={() => run(payment, 'record')} className="rounded-lg bg-forest-600 px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50">Pay now</button>
                <button disabled={busy === payment.id} onClick={() => run(payment, 'cancel')} className="rounded-lg border border-sage-300 px-3 py-1.5 text-xs disabled:opacity-50">Cancel</button>
              </div>
            </Card>
          ))}
          {!data.upcoming.length && <Card className="p-4 text-sm text-mute">No upcoming payments.</Card>}
        </div>
      </section>
      <section>
        <h2 className="mb-2 text-sm font-semibold">Recent history</h2>
        <div className="space-y-2">
          {data.history.map((payment) => (
            <Card key={payment.id} className="p-4">
              <div className="flex justify-between gap-3"><div><p className="font-medium">{payment.party_name}</p><p className="text-xs text-mute">{payment.status_label}</p></div><p className="text-sm font-semibold">{kes(payment.amount)}</p></div>
            </Card>
          ))}
        </div>
      </section>
    </div>
  )
}
