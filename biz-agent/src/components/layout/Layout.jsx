import { useEffect, useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { Mic, Home, Wallet as WalletIcon, Boxes as BoxesIcon, MoreHorizontal, LayoutDashboard, Sparkles, Wallet, Boxes, CalendarDays, BarChart3, Settings, Menu, X, Bell, PanelLeftClose, PanelLeftOpen } from 'lucide-react'
import { business as fallbackBusiness } from '../../data/mockData.js'
import { api } from '../../services/api.js'
import VoiceSheet from '../assistant/VoiceSheet.jsx'

const nav = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard }, { to: '/assistant', label: 'AI Assistant', icon: Sparkles },
  { to: '/payments', label: 'Payments', icon: Wallet }, { to: '/inventory', label: 'Inventory', icon: Boxes },
  { to: '/schedule', label: 'Schedule', icon: CalendarDays }, { to: '/reports', label: 'Reports', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: Settings } ]
const notes = ['Payment of KES 16,800 is pending approval', 'Bar soap is out of stock', 'Weekly report is ready']

function Sidebar({ collapsed, onNavigate }) {
  return (
    <nav aria-label="Main" className="flex flex-col gap-1 px-3 py-4">
      {nav.map(({ to, label, icon: Icon }) => (
        <NavLink key={to} to={to} end={to === '/'} onClick={onNavigate} title={label}
          className={({ isActive }) => `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
            isActive ? 'bg-white/15 text-white' : 'text-forest-200 hover:bg-white/10 hover:text-white'} ${collapsed ? 'justify-center' : ''}`}>
          <Icon size={18} aria-hidden /> {!collapsed && label}
        </NavLink>))}
    </nav>)
}

export default function Layout() {
  const [collapsed, setCollapsed] = useState(false)
  const [mobile, setMobile] = useState(false)
  const [bell, setBell] = useState(false)
  const [voiceOpen, setVoiceOpen] = useState(false)
  const [business, setBusiness] = useState(fallbackBusiness)
  useEffect(() => { api('/api/business').then(setBusiness).catch(() => {}) }, [])
  return (
    <div className="flex min-h-screen">
      <aside className={`hidden lg:flex flex-col bg-forest-800 transition-all duration-200 ${collapsed ? 'w-[72px]' : 'w-60'}`}>
        <div className={`flex h-16 items-center px-5 font-display text-lg font-semibold text-white ${collapsed ? 'justify-center px-0' : ''}`}>
          {collapsed ? 'D' : 'Duka AI'}</div>
        <Sidebar collapsed={collapsed} />
        <button onClick={() => setCollapsed(!collapsed)} aria-label="Toggle sidebar"
          className="mx-3 mt-auto mb-4 flex items-center justify-center gap-2 rounded-lg py-2 text-sm text-forest-200 hover:bg-white/10">
          {collapsed ? <PanelLeftOpen size={18} /> : <><PanelLeftClose size={18} /> Collapse</>}
        </button>
      </aside>

      {mobile && (<div className="fixed inset-0 z-40 lg:hidden"><div className="absolute inset-0 bg-black/40" onClick={() => setMobile(false)} />
        <aside className="relative h-full w-64 bg-forest-800">
          <div className="flex h-16 items-center justify-between px-5 font-display text-lg font-semibold text-white">Duka AI
            <button onClick={() => setMobile(false)} aria-label="Close menu"><X size={20} /></button></div>
          <Sidebar onNavigate={() => setMobile(false)} /></aside></div>)}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-sage-200 bg-paper/90 px-4 backdrop-blur lg:px-8">
          <button className="lg:hidden" onClick={() => setMobile(true)} aria-label="Open menu"><Menu size={22} /></button>
          <div className="min-w-0 flex-1"><p className="truncate text-sm font-semibold">{business.name}</p><p className="text-xs text-mute">{business.type}</p></div>
          <div className="relative">
            <button onClick={() => setBell(!bell)} aria-label="Notifications" className="relative rounded-lg p-2 hover:bg-sage-100">
              <Bell size={20} /><span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-bad" /></button>
            {bell && (<div className="absolute right-0 mt-2 w-72 rounded-xl border border-sage-200 bg-white p-2 shadow-lg">
              {notes.map((n) => <p key={n} className="rounded-lg px-3 py-2 text-sm hover:bg-sage-50">{n}</p>)}</div>)}
          </div>
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-forest-600 text-sm font-semibold text-white" aria-label="Profile">ZA</div>
        </header>
        <main className="flex-1 px-4 pb-28 pt-6 lg:px-8 lg:pb-8"><Outlet context={{ openVoice: () => setVoiceOpen(true) }} /></main>
      </div>
      <button onClick={() => setVoiceOpen(true)} aria-label="Ask Duka AI by voice"
        className="fixed bottom-6 right-6 z-30 hidden h-14 w-14 items-center justify-center rounded-full bg-forest-600 text-white shadow-lg hover:bg-forest-700 lg:flex"><Mic size={24} /></button>
      <nav aria-label="Quick" className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 items-end border-t border-sage-200 bg-white px-2 pb-2 pt-1 lg:hidden">
        {[['/', 'Home', Home], ['/payments', 'Payments', WalletIcon]].map(([to, l, I]) => (
          <NavLink key={to} to={to} end className={({ isActive }) => `flex flex-col items-center gap-0.5 py-1 text-xs ${isActive ? 'text-forest-600 font-semibold' : 'text-mute'}`}><I size={20} />{l}</NavLink>))}
        <button onClick={() => setVoiceOpen(true)} aria-label="Ask Duka AI by voice" className="-mt-6 mx-auto flex h-14 w-14 flex-col items-center justify-center rounded-full bg-forest-600 text-white shadow-lg ring-4 ring-white"><Mic size={24} /></button>
        {[['/inventory', 'Stock', BoxesIcon], ['/settings', 'More', MoreHorizontal]].map(([to, l, I]) => (
          <NavLink key={to} to={to} className={({ isActive }) => `flex flex-col items-center gap-0.5 py-1 text-xs ${isActive ? 'text-forest-600 font-semibold' : 'text-mute'}`}><I size={20} />{l}</NavLink>))}
      </nav>
      <VoiceSheet open={voiceOpen} onClose={() => setVoiceOpen(false)} />
    </div>)
}
