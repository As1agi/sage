import { Routes, Route } from 'react-router-dom'
import Layout from './components/layout/Layout.jsx'
import Dashboard from './pages/Dashboard.jsx'
import ComingNext from './pages/ComingNext.jsx'
export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Dashboard />} />
        <Route path="assistant" element={<ComingNext title="AI Assistant" />} />
        <Route path="payments" element={<ComingNext title="Payments" />} />
        <Route path="inventory" element={<ComingNext title="Inventory" />} />
        <Route path="schedule" element={<ComingNext title="Schedule" />} />
        <Route path="reports" element={<ComingNext title="Reports" />} />
        <Route path="settings" element={<ComingNext title="Settings" />} />
      </Route>
    </Routes>
  )
}
