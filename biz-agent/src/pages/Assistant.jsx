import { useEffect, useRef, useState } from 'react'
import { Mic, Square, Send, Sparkles } from 'lucide-react'
import Card from '../components/ui/Card.jsx'
import { api } from '../services/api.js'
import { voice } from '../services/voice/voiceService.js'

const suggestions = [
  'Show my pending payments',
  'How much did I make today?',
  'Pay Kisumu Dairy 16800 now',
  'Request 5000 from Otieno Hardware',
]

export default function Assistant() {
  const [messages, setMessages] = useState([
    { role: 'assistant', text: 'Ask me about sales, payments, or schedule a new payment.' },
  ])
  const [text, setText] = useState('')
  const [listening, setListening] = useState(false)
  const [busy, setBusy] = useState(false)
  const endRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, busy])

  const send = async (value) => {
    const transcript = value.trim()
    if (!transcript || busy) return
    setText('')
    setMessages((current) => [...current, { role: 'user', text: transcript }])
    setBusy(true)
    try {
      const response = await api('/api/process-text', {
        method: 'POST',
        body: JSON.stringify({ transcript }),
      })
      const outcome = response.outcome
      setMessages((current) => [
        ...current,
        {
          role: 'assistant',
          text: outcome?.message || response.command?.user_feedback || 'I processed the request.',
          outcome,
          command: response.command?.command,
        },
      ])
    } catch (error) {
      setMessages((current) => [
        ...current,
        { role: 'assistant', text: error.message, error: true },
      ])
    } finally {
      setBusy(false)
    }
  }

  const toggleVoice = () => {
    if (listening) {
      voice.stop()
      setListening(false)
      return
    }
    voice.start({
      onTranscript: (heard, final) => {
        setText(heard)
        if (final) send(heard)
      },
      onState: (state) => setListening(state === 'listening'),
      onError: (error) => {
        setListening(false)
        setMessages((current) => [
          ...current,
          { role: 'assistant', text: error.message, error: true },
        ])
      },
    })
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-8.5rem)] max-w-2xl flex-col">
      <div className="mb-3 flex items-center gap-2">
        <span className="flex h-9 w-9 items-center justify-center rounded-full bg-forest-600 text-white"><Sparkles size={17} /></span>
        <div><h1 className="font-display text-xl font-semibold">Duka AI Assistant</h1><p className="text-xs text-mute">Text or voice commands</p></div>
      </div>

      <Card className="flex min-h-0 flex-1 flex-col overflow-hidden p-0">
        <div className="flex-1 space-y-3 overflow-y-auto p-4">
          {messages.map((message, index) => (
            <div key={index} className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm ${
                message.role === 'user'
                  ? 'rounded-br-md bg-forest-600 text-white'
                  : message.error
                    ? 'rounded-bl-md border border-red-200 bg-red-50 text-bad'
                    : 'rounded-bl-md border border-sage-200 bg-sage-50 text-ink'
              }`}>
                <p>{message.text}</p>
                {message.command && <p className="mt-2 text-xs opacity-70">Command: {message.command}</p>}
              </div>
            </div>
          ))}
          {busy && <div className="flex justify-start"><div className="rounded-2xl rounded-bl-md bg-sage-50 px-4 py-3 text-sm text-mute">Thinking...</div></div>}
          <div ref={endRef} />
        </div>

        <div className="border-t border-sage-200 p-3">
          <div className="mb-2 flex gap-2 overflow-x-auto pb-1">
            {suggestions.map((suggestion) => (
              <button key={suggestion} onClick={() => send(suggestion)} disabled={busy}
                className="shrink-0 rounded-full border border-sage-300 px-3 py-1 text-xs hover:bg-sage-100 disabled:opacity-50">{suggestion}</button>
            ))}
          </div>
          <div className="flex items-end gap-2">
            <textarea
              value={text}
              onChange={(event) => setText(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === 'Enter' && !event.shiftKey) {
                  event.preventDefault()
                  send(text)
                }
              }}
              rows={1}
              placeholder="Enter a text command..."
              aria-label="Text command"
              className="max-h-32 min-h-11 min-w-0 flex-1 resize-y rounded-xl border border-sage-300 bg-white px-3 py-3 text-sm"
            />
            <button
              onClick={toggleVoice}
              aria-label={listening ? 'Stop voice input' : 'Start voice input'}
              className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${listening ? 'bg-bad text-white' : 'border border-sage-300 text-forest-700 hover:bg-sage-100'}`}
            >
              {listening ? <Square size={18} /> : <Mic size={19} />}
            </button>
            <button onClick={() => send(text)} disabled={!text.trim() || busy} aria-label="Send command"
              className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-forest-600 text-white disabled:opacity-50">
              <Send size={18} />
            </button>
          </div>
          {!voice.isSupported() && <p className="mt-2 text-xs text-mute">Voice input is unavailable in this browser. Text commands still work.</p>}
        </div>
      </Card>
    </div>
  )
}
