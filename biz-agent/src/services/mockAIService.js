// Frontend-only mock. Replace with a real API client later: sendMessage(text) -> Promise<string>
import { periods, summary, transactions, lowStock } from '../data/mockData.js'
import { kes } from '../utils/format.js'

export async function sendMessage(text) {
  const t = text.toLowerCase()
  await new Promise((r) => setTimeout(r, 700))
  if (/remind/.test(t)) {
    const what = text.replace(/remind me (to )?/i, '').trim() || 'that'
    return `Done. I have set a reminder to ${what}. You can see it on your schedule.`
  }
  if (/pending/.test(t)) {
    const p = transactions.filter((x) => x.status === 'Pending')
    return `You have ${p.length} pending payments worth ${kes(summary.pending)}, including ${p[0].party} and ${p[1].party}.`
  }
  if (/stock|inventory/.test(t)) {
    const out = lowStock.filter((s) => s.qty === 0).map((s) => s.name)
    return `${lowStock.length} products are running low. ${out.length ? out.join(', ') + ' is out of stock. ' : ''}Do you want me to prepare a restock reminder?`
  }
  if (/expense|spend/.test(t)) return `You have spent ${kes(periods.week.expenses)} this week, and ${kes(periods.today.expenses)} today.`
  if (/report|summary/.test(t)) {
    const w = periods.week
    return `This week: revenue ${kes(w.revenue)}, expenses ${kes(w.expenses)}, profit ${kes(w.revenue - w.expenses)}. ${summary.pending ? `${kes(summary.pending)} is still pending.` : ''}`
  }
  if (/make|made|sales|revenue|today|earn/.test(t)) return `You have made ${kes(periods.today.revenue)} today, with ${kes(periods.today.cash)} received in cash.`
  return 'I can check sales, expenses, stock and pending payments, or set a reminder. Try asking how much you made today.'
}
