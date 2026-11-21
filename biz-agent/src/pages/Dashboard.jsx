import { useEffect, useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { Plus, Archive, Receipt, Clock, Users, BarChart3, IdCard, CreditCard, Sparkles, Mic } from 'lucide-react'
import Card from '../components/ui/Card.jsx'
import { business as fallbackBusiness, periods as fallbackPeriods } from '../data/mockData.js'
import { api } from '../services/api.js'
import { kes, kesShort } from '../utils/format.js'

const tabs = [['today', 'Today'], ['week', '7 days'], ['month', '30 days']]
const actions = [
  ['Log sale', Plus, '/payments', true], ['Add stock', Archive, '/inventory'], ['Add expense', Receipt, '/payments'], ['Hold order', Clock, '/payments'],
  ['Customers', Users, '/payments'], ['Reports', BarChart3, '/reports'], ['Staff', IdCard, '/settings'], ['View debts', CreditCard, '/payments'] ]

export default function Dashboard() {
  const [tab, setTab] = useState('today')
  const [dashboards, setDashboards] = useState({})
  const [loading, setLoading] = useState(true)
  const { openVoice } = useOutletContext()
  useEffect(() => {
    Promise.all(['today', 'week', 'month'].map((period) => api(`/api/dashboard?period=${period}`).then((data) => [period, data])))
      .then((entries) => setDashboards(Object.fromEntries(entries)))
      .finally(() => setLoading(false))
  }, [])
  const live = dashboards[tab]
  const liveMonth = dashboards.month
  const p = live ? { label: live.label, revenue: live.money_in, expenses: live.money_out, cash: live.net } : fallbackPeriods[tab]
  const m = liveMonth ? { revenue: liveMonth.money_in, expenses: liveMonth.money_out } : fallbackPeriods.month
  const business = live?.business || fallbackBusiness
  return (
    <div className="mx-auto max-w-xl space-y-4">
      <section className="rounded-3xl bg-forest-700 px-5 pb-12 pt-5 text-white">
        <p className="text-xs text-forest-200">Hello, {business.owner.split(' ')[0]}</p>
        <p className="font-display text-lg font-semibold">{business.name}</p>
        <div className="mt-4 inline-flex rounded-full bg-forest-900/40 p-1" role="tablist" aria-label="Period">
          {tabs.map(([k, l]) => (<button key={k} role="tab" aria-selected={tab === k} onClick={() => setTab(k)}
            className={`rounded-full px-4 py-1.5 text-sm transition-colors ${tab === k ? 'bg-white font-semibold text-forest-800' : 'text-forest-200'}`}>{l}</button>))}</div>
        <div className="mt-4 flex items-center justify-between"><p className="text-sm text-forest-200">{p.label}</p>
          <span className="rounded-full bg-white/15 px-2 py-0.5 text-xs">Live</span></div>
        <p className="mt-1 font-display text-4xl font-bold">{kes(p.revenue)}</p>
        <div className="mt-3 h-1 w-10 rounded bg-amber-400" /><p className="mt-2 text-sm text-forest-200">Cash <span className="font-semibold text-white">{kes(p.cash)}</span></p>
      </section>

      <Card className="-mt-10 mx-2 p-4 shadow-sm">
        <div className="grid grid-cols-4 gap-y-4">
          {actions.map(([l, I, to, primary]) => (
            <Link key={l} to={to} className="flex flex-col items-center gap-1.5 text-center text-xs">
              <span className={`flex h-12 w-12 items-center justify-center rounded-xl ${primary ? 'bg-forest-600 text-white' : 'bg-sage-100 text-forest-700'}`}><I size={20} /></span>{l}</Link>))}</div>
      </Card>

      <button onClick={openVoice} className="flex w-full items-center gap-3 rounded-xl border border-forest-200 bg-forest-50 px-4 py-3 text-left text-sm text-forest-800 hover:bg-forest-100">
        <Sparkles size={18} className="text-forest-500" /><span className="flex-1">Ask Duka AI. Tap and say "How much did I make today?"</span><Mic size={18} /></button>

      <div><h2 className="mb-2 text-sm font-semibold">This month</h2>
        <div className="grid grid-cols-3 gap-2">
          {[['Revenue', m.revenue, ''], ['Expenses', m.expenses, 'text-bad'], ['Profit', m.revenue - m.expenses, 'text-ok']].map(([l, v, c]) => (
            <Card key={l} className="p-3"><p className="text-xs text-mute">{l}</p><p className={`mt-1 text-sm font-semibold ${c}`}>{kesShort(v)}</p></Card>))}</div></div>


    </div>)
}
