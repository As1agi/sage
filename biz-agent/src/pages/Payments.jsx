import { useEffect, useState } from 'react'
import { api } from '../services/api.js'
import Card from '../components/ui/Card.jsx'
import { kes } from '../utils/format.js'

export default function Payments() {
  const [data, setData] = useState({ upcoming: [], history: [], claims: [] })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(null)
  const [notice, setNotice] = useState('')
  const [tab, setTab] = useState('upcoming')
  const [period, setPeriod] = useState('month')
  const [receipt, setReceipt] = useState({ party: '', amount: '', method: 'M-Pesa', note: '' })

  const load = async () => {
    setError('')
    try { setData(await api('/api/payments')) }
    catch (err) { setError(err.message) }
  }
  useEffect(() => { load() }, [])

  const recordReceipt = async (event) => {
    event.preventDefault()
    setBusy('receipt')
    setError('')
    setNotice('')
    try {
      await api('/api/receipts', {
        method: 'POST',
        body: JSON.stringify(receipt),
      })
      setNotice(`Received ${kes(receipt.amount)} from ${receipt.party || 'customer'} recorded.`)
      setReceipt({ party: '', amount: '', method: 'M-Pesa', note: '' })
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(null)
    }
  }

  const run = async (payment, action) => {
    setBusy(payment.id)
    setNotice('')
    try {
      const result = await api(`/api/payments/${payment.id}/${action}`, { method: 'POST' })
      setNotice(action === 'record'
        ? (result.message || (payment.direction === 'in'
          ? `M-Pesa STK push sent to ${payment.party_name}.`
          : `M-Pesa payment to ${payment.party_name} initiated.`))
        : `Payment to ${payment.party_name} cancelled.`)
      await load()
    } catch (err) { setError(err.message) }
    finally { setBusy(null) }
  }

  const sent = data.history.filter((payment) => payment.direction === 'out' && payment.status === 'completed')
  const received = data.history.filter((payment) => payment.direction === 'in' && payment.status === 'completed')

  return (
    <div className="mx-auto max-w-xl space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h1 className="font-display text-2xl font-semibold">Payments</h1>
        <div className="flex items-center gap-2">
          <select value={period} onChange={(event) => setPeriod(event.target.value)} aria-label="Report period"
            className="rounded-lg border border-sage-300 bg-white px-2 py-2 text-xs">
            <option value="today">Today</option>
            <option value="week">7 days</option>
            <option value="month">30 days</option>
          </select>
          <a href={`/api/reports/financial.pdf?period=${period}`} target="_blank" rel="noreferrer"
            className="whitespace-nowrap rounded-lg bg-forest-600 px-3 py-2 text-xs font-semibold text-white hover:bg-forest-700">
            Export PDF
          </a>
        </div>
      </div>
      {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-bad">{error}</p>}
      {notice && <p className="rounded-lg border border-sage-200 bg-forest-50 px-3 py-2 text-sm text-forest-800">{notice}</p>}
      <nav aria-label="Payment categories" className="grid grid-cols-3 rounded-xl border border-sage-200 bg-sage-50 p-1">
        {[
          ['upcoming', 'Upcoming'],
          ['received', 'Received'],
          ['sent', 'Sent'],
        ].map(([key, label]) => (
          <button key={key} onClick={() => setTab(key)}
            className={`rounded-lg px-3 py-2 text-xs font-semibold ${tab === key ? 'bg-white text-forest-700 shadow-sm' : 'text-mute'}`}>
            {label}
          </button>
        ))}
      </nav>

      {tab === 'upcoming' && <section>
        <div className="space-y-2">
          {data.upcoming.map((payment) => (
            <Card key={payment.id} className="p-4">
              <div className="flex items-start justify-between gap-3">
                <div><p className="font-semibold">{payment.party_name}</p><p className="text-xs text-mute">{payment.purpose || payment.status_label} - {payment.when_label}</p></div>
                <p className="font-semibold">{kes(payment.amount)}</p>
              </div>
              <div className="mt-3 flex gap-2">
                <button disabled={busy === payment.id} onClick={() => run(payment, 'record')} className="rounded-lg bg-forest-600 px-3 py-1.5 text-xs font-semibold text-white disabled:opacity-50">
                  {payment.direction === 'in' ? 'Send STK push' : 'Pay now'}
                </button>
                <button disabled={busy === payment.id} onClick={() => run(payment, 'cancel')} className="rounded-lg border border-sage-300 px-3 py-1.5 text-xs disabled:opacity-50">Cancel</button>
              </div>
            </Card>
          ))}
          {!data.upcoming.length && <Card className="p-4 text-sm text-mute">No upcoming payments.</Card>}
        </div>
      </section>}

      {tab === 'received' && <section className="space-y-3">
        <Card className="p-4">
          <h2 className="text-sm font-semibold">Record money received</h2>
          <form onSubmit={recordReceipt} className="mt-3 grid gap-2 sm:grid-cols-2">
            <input value={receipt.party} onChange={(event) => setReceipt({ ...receipt, party: event.target.value })}
              placeholder="From / customer" aria-label="Received from" className="rounded-lg border border-sage-300 px-3 py-2 text-sm" />
            <input value={receipt.amount} onChange={(event) => setReceipt({ ...receipt, amount: event.target.value })}
              required inputMode="numeric" placeholder="Amount" aria-label="Received amount" className="rounded-lg border border-sage-300 px-3 py-2 text-sm" />
            <select value={receipt.method} onChange={(event) => setReceipt({ ...receipt, method: event.target.value })}
              aria-label="Received method" className="rounded-lg border border-sage-300 bg-white px-3 py-2 text-sm">
              <option>M-Pesa</option><option>Cash</option><option>Bank</option><option>Till</option>
            </select>
            <input value={receipt.note} onChange={(event) => setReceipt({ ...receipt, note: event.target.value })}
              placeholder="Note" aria-label="Receipt note" className="rounded-lg border border-sage-300 px-3 py-2 text-sm" />
            <button type="submit" disabled={busy === 'receipt'} className="rounded-lg bg-forest-600 px-3 py-2 text-sm font-semibold text-white sm:col-span-2 disabled:opacity-50">
              {busy === 'receipt' ? 'Recording...' : 'Record receipt'}
            </button>
          </form>
        </Card>
        <div className="space-y-2">
          {received.map((payment) => (
            <Card key={payment.id} className="p-4">
              <div className="flex justify-between gap-3"><div><p className="font-medium">{payment.party_name}</p><p className="text-xs text-mute">{payment.method} · {payment.when_label}</p></div><p className="text-sm font-semibold text-ok">+{kes(payment.amount)}</p></div>
            </Card>
          ))}
          {!received.length && <Card className="p-4 text-sm text-mute">No received payments in recent history.</Card>}
        </div>
      </section>}

      {tab === 'sent' && <section>
        <div className="space-y-2">
          {sent.map((payment) => (
            <Card key={payment.id} className="p-4">
              <div className="flex justify-between gap-3"><div><p className="font-medium">{payment.party_name}</p><p className="text-xs text-mute">{payment.method} · {payment.status_label}</p></div><p className="text-sm font-semibold text-bad">-{kes(payment.amount)}</p></div>
            </Card>
          ))}
          {!sent.length && <Card className="p-4 text-sm text-mute">No sent payments in recent history.</Card>}
        </div>
      </section>}
    </div>
  )
}
