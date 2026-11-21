import { Routes, Route } from 'react-router-dom'
import Layout from './components/layout/Layout.jsx'
import Dashboard from './pages/Dashboard.jsx'
import ComingNext from './pages/ComingNext.jsx'
import Payments from './pages/Payments.jsx'
import Assistant from './pages/Assistant.jsx'
import Settings from './pages/Settings.jsx'
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="assistant" element={<Assistant />} />
        <Route path="payments" element={<Payments />} />
        <Route path="inventory" element={<ComingNext title="Inventory" />} />
        <Route path="schedule" element={<ComingNext title="Schedule" />} />
        <Route path="reports" element={<ComingNext title="Reports" />} />
        <Route path="settings" element={<Settings />} />
      </Route>
    </Routes>
  )
}
