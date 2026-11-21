import { useEffect, useState } from 'react'
import { Plus, Trash2, UserRound } from 'lucide-react'
import Card from '../components/ui/Card.jsx'
import { api } from '../services/api.js'

const emptyAlias = { alias: '', display_name: '', phone: '', channel: 'mpesa' }

export default function Settings() {
  const [aliases, setAliases] = useState([])
  const [form, setForm] = useState(emptyAlias)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState(false)

  const load = async () => {
    try {
      const data = await api('/api/aliases')
      setAliases(data.aliases)
    } catch (err) {
      setError(err.message)
    }
  }

  useEffect(() => { load() }, [])

  const addAlias = async (event) => {
    event.preventDefault()
    setError('')
    setNotice('')
    setBusy(true)
    try {
      await api('/api/aliases', {
        method: 'POST',
        body: JSON.stringify(form),
      })
      setForm(emptyAlias)
      setNotice('Alias saved. It can now be used in text and voice payment commands.')
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const removeAlias = async (alias) => {
    setError('')
    setNotice('')
    try {
      await api(`/api/aliases/${alias.id}`, { method: 'DELETE' })
      setNotice(`${alias.display_name} alias removed.`)
      await load()
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <div>
        <h1 className="font-display text-2xl font-semibold">Settings</h1>
        <p className="mt-1 text-sm text-mute">Configure recipients and payment aliases.</p>
      </div>

      {error && <p className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-bad">{error}</p>}
      {notice && <p className="rounded-lg border border-sage-200 bg-forest-50 px-3 py-2 text-sm text-forest-800">{notice}</p>}

      <Card className="p-5">
        <h2 className="font-display text-lg font-semibold">Payment aliases</h2>
        <p className="mt-1 text-sm text-mute">Use a short name in commands such as “Pay dairy 16800 tomorrow”.</p>

        <form onSubmit={addAlias} className="mt-4 grid gap-3 sm:grid-cols-2">
          <label className="text-xs font-medium">Alias
            <input required value={form.alias} onChange={(event) => setForm({ ...form, alias: event.target.value })}
              placeholder="e.g. dairy" className="mt-1 block w-full rounded-lg border border-sage-300 px-3 py-2 text-sm" />
          </label>
          <label className="text-xs font-medium">Display name
            <input required value={form.display_name} onChange={(event) => setForm({ ...form, display_name: event.target.value })}
              placeholder="Kisumu Dairy Co-op" className="mt-1 block w-full rounded-lg border border-sage-300 px-3 py-2 text-sm" />
          </label>
          <label className="text-xs font-medium">Phone or account
            <input value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })}
              placeholder="0712..." className="mt-1 block w-full rounded-lg border border-sage-300 px-3 py-2 text-sm" />
          </label>
          <label className="text-xs font-medium">Channel
            <select value={form.channel} onChange={(event) => setForm({ ...form, channel: event.target.value })}
              className="mt-1 block w-full rounded-lg border border-sage-300 bg-white px-3 py-2 text-sm">
              <option value="mpesa">M-Pesa</option>
              <option value="till">Till</option>
              <option value="bank">Bank</option>
              <option value="cash">Cash</option>
            </select>
          </label>
          <button type="submit" disabled={busy} className="flex items-center justify-center gap-2 rounded-lg bg-forest-600 px-4 py-2.5 text-sm font-semibold text-white sm:col-span-2 disabled:opacity-50">
            <Plus size={16} /> {busy ? 'Saving...' : 'Add alias'}
          </button>
        </form>
      </Card>

      <Card className="p-5">
        <h2 className="mb-3 font-display text-lg font-semibold">Saved aliases</h2>
        <div className="space-y-2">
          {aliases.map((alias) => (
            <div key={alias.id} className="flex items-center gap-3 rounded-xl border border-sage-200 px-3 py-3">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-sage-100 text-forest-700"><UserRound size={18} /></span>
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-semibold">{alias.alias}</p>
                <p className="truncate text-xs text-mute">{alias.display_name} · {alias.phone || 'No phone'} · {alias.channel}</p>
              </div>
              <button onClick={() => removeAlias(alias)} aria-label={`Remove ${alias.alias}`} className="rounded-lg p-2 text-bad hover:bg-red-50"><Trash2 size={16} /></button>
            </div>
          ))}
          {!aliases.length && <p className="text-sm text-mute">No aliases configured yet.</p>}
        </div>
      </Card>
    </div>
  )
}
