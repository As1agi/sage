import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from 'recharts'
import { ArrowDownLeft, ArrowUpRight, Clock, AlertTriangle } from 'lucide-react'
import { Link } from 'react-router-dom'
import Card from '../components/ui/Card.jsx'
import { summary, cashflow, transactions, reminders, lowStock, activity } from '../data/mockData.js'
import { kes, kesShort } from '../utils/format.js'

function Stat({ label, value, note, tone }) {
  return (<Card className="p-5"><p className="text-sm text-mute">{label}</p>
    <p className="mt-2 font-display text-2xl font-semibold">{value}</p>
    <p className={`mt-1 text-xs ${tone}`}>{note}</p></Card>)
}
const statusStyle = { Completed: 'bg-forest-50 text-ok', Pending: 'bg-amber-50 text-warn' }

export default function Dashboard() {
  const net = summary.revenue - summary.expenses
  return (
    <div className="mx-auto max-w-6xl space-y-6">
      <div><h1 className="font-display text-2xl font-semibold">Good morning, Zawadi</h1>
        <p className="text-sm text-mute">Here is how the business did this week.</p></div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Total revenue" value={kes(summary.revenue)} note={`Up ${summary.revenueDelta}% on last week`} tone="text-ok" />
        <Stat label="Total expenses" value={kes(summary.expenses)} note={`Up ${summary.expenseDelta}% on last week`} tone="text-warn" />
        <Stat label="Net cash movement" value={kes(net)} note="Revenue minus expenses" tone="text-mute" />
        <Stat label="Pending payments" value={kes(summary.pending)} note="2 awaiting approval" tone="text-warn" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-5 lg:col-span-2">
          <h2 className="font-semibold">Revenue and expenses</h2>
          <div className="mt-4 h-64"><ResponsiveContainer width="100%" height="100%">
            <AreaChart data={cashflow}><CartesianGrid stroke="#E7ECE2" vertical={false} />
              <XAxis dataKey="day" tickLine={false} axisLine={false} fontSize={12} />
              <YAxis tickFormatter={kesShort} tickLine={false} axisLine={false} fontSize={12} width={70} />
              <Tooltip formatter={(v) => kes(v)} />
              <Area type="monotone" dataKey="revenue" name="Revenue" stroke="#25573F" fill="#B9D1C2" fillOpacity={0.6} />
              <Area type="monotone" dataKey="expenses" name="Expenses" stroke="#B7791F" fill="#F3E3C3" fillOpacity={0.5} />
            </AreaChart></ResponsiveContainer></div>
        </Card>

        <Card className="p-5"><h2 className="font-semibold">Upcoming reminders</h2>
          <ul className="mt-3 space-y-3">{reminders.map((r) => (
            <li key={r.id} className="flex gap-3"><Clock size={16} className="mt-1 text-forest-500" />
              <div><p className="text-sm font-medium">{r.title}</p><p className="text-xs text-mute">{r.when}</p></div></li>))}</ul>
          <Link to="/schedule" className="mt-4 inline-block text-sm font-medium text-forest-600 hover:underline">Open schedule</Link>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="p-5 lg:col-span-2"><div className="flex items-center justify-between"><h2 className="font-semibold">Recent transactions</h2>
          <Link to="/payments" className="text-sm font-medium text-forest-600 hover:underline">View all</Link></div>
          <ul className="mt-3 divide-y divide-sage-100">{transactions.map((t) => (
            <li key={t.id} className="flex items-center gap-3 py-3">
              <span className={`flex h-9 w-9 items-center justify-center rounded-full ${t.type === 'in' ? 'bg-forest-50 text-ok' : 'bg-sage-100 text-mute'}`}>
                {t.type === 'in' ? <ArrowDownLeft size={16} /> : <ArrowUpRight size={16} />}</span>
              <div className="min-w-0 flex-1"><p className="truncate text-sm font-medium">{t.party}</p><p className="text-xs text-mute">{t.method} · {t.time}</p></div>
              <div className="text-right"><p className="text-sm font-semibold">{t.type === 'in' ? '+' : '-'}{kes(t.amount)}</p>
                <span className={`rounded-full px-2 py-0.5 text-xs ${statusStyle[t.status]}`}>{t.status}</span></div></li>))}</ul>
        </Card>

        <div className="space-y-6">
          <Card className="p-5"><h2 className="font-semibold">Low-stock alerts</h2>
            <ul className="mt-3 space-y-3">{lowStock.map((s) => (
              <li key={s.name} className="flex items-center gap-3"><AlertTriangle size={16} className={s.qty === 0 ? 'text-bad' : 'text-warn'} />
                <div className="flex-1"><p className="text-sm font-medium">{s.name}</p>
                  <p className="text-xs text-mute">{s.qty === 0 ? 'Out of stock' : `${s.qty} left, restock at ${s.threshold}`}</p></div></li>))}</ul></Card>
          <Card className="p-5"><h2 className="font-semibold">Business activity</h2>
            <ul className="mt-3 space-y-2 text-sm text-mute">{activity.map((a) => <li key={a}>{a}</li>)}</ul></Card>
        </div>
      </div>
    </div>)
}
