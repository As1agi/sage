export const business = { name: 'Mama Zawadi General Store', owner: 'Zawadi Achieng', type: 'Retail' }
export const summary = { revenue: 486500, expenses: 312800, pending: 74200, revenueDelta: 12.4, expenseDelta: 4.1 }
export const cashflow = [
  { day: 'Mon', revenue: 58000, expenses: 41000 }, { day: 'Tue', revenue: 64000, expenses: 39500 },
  { day: 'Wed', revenue: 71500, expenses: 52000 }, { day: 'Thu', revenue: 62000, expenses: 44800 },
  { day: 'Fri', revenue: 88000, expenses: 47000 }, { day: 'Sat', revenue: 96500, expenses: 51500 },
  { day: 'Sun', revenue: 46500, expenses: 36000 } ]
export const transactions = [
  { id: 'TXN-1042', party: 'Wanjiru Kamau', amount: 12500, type: 'in', status: 'Completed', method: 'M-Pesa', time: 'Today, 10:42' },
  { id: 'TXN-1041', party: 'Unga Wholesalers', amount: 38000, type: 'out', status: 'Completed', method: 'Bank', time: 'Today, 09:15' },
  { id: 'TXN-1040', party: 'Otieno Hardware', amount: 21400, type: 'in', status: 'Pending', method: 'M-Pesa', time: 'Yesterday' },
  { id: 'TXN-1039', party: 'Kisumu Dairy Co-op', amount: 16800, type: 'out', status: 'Pending', method: 'M-Pesa', time: 'Yesterday' },
  { id: 'TXN-1038', party: 'Achieng Mwangi', amount: 4200, type: 'in', status: 'Completed', method: 'Cash', time: '17 Nov' } ]
export const reminders = [
  { id: 1, title: 'Pay Kisumu Dairy Co-op', when: 'Tomorrow, 9:00', kind: 'Payment' },
  { id: 2, title: 'Sugar delivery arrives', when: 'Fri, 14:00', kind: 'Delivery' },
  { id: 3, title: 'KRA monthly return', when: 'Mon, 12:00', kind: 'Task' } ]
export const lowStock = [
  { name: 'Cooking oil 2L', qty: 6, threshold: 15 }, { name: 'Maize flour 2kg', qty: 11, threshold: 40 },
  { name: 'Bar soap', qty: 0, threshold: 20 } ]
export const activity = [
  'Assistant prepared a payment request for Otieno Hardware', 'Stock of Bar soap reached zero',
  'Weekly report was generated on Sunday', 'Reminder created: Pay Kisumu Dairy Co-op' ]
export const periods = {
  today: { label: 'Revenue today', revenue: 71500, expenses: 24800, cash: 38200 },
  week: { label: 'Revenue this week', revenue: 486500, expenses: 312800, cash: 214000 },
  month: { label: 'Revenue this month', revenue: 1920000, expenses: 1210000, cash: 860000 } }
