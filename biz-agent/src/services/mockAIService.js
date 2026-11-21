import { api } from './api.js'

export async function sendMessage(text) {
  const result = await api('/api/process-text', {
    method: 'POST',
    body: JSON.stringify({ transcript: text }),
  })
  return result.outcome?.message || result.command?.user_feedback || 'I could not find an answer.'
}
