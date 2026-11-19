import { useEffect, useRef, useState } from 'react'
import { Mic, Square, X, Send } from 'lucide-react'
import { voice } from '../../services/voice/voiceService.js'
import { sendMessage } from '../../services/mockAIService.js'

const prompts = ['How much did I make today?', 'Show me pending payments', 'How much stock do I have?', 'Remind me to pay my supplier tomorrow']
const labels = { idle: 'Tap the mic and speak', listening: 'Listening…', processing: 'Thinking…', speaking: 'Speaking…', error: 'Something went wrong' }

export default function VoiceSheet({ open, onClose }) {
  const [state, setState] = useState('idle')
  const [heard, setHeard] = useState('')
  const [reply, setReply] = useState('')
  const [error, setError] = useState('')
  const [typed, setTyped] = useState('')
  const busy = useRef(false)

  const ask = async (text) => {
    if (!text.trim() || busy.current) return
    busy.current = true; setHeard(text); setReply(''); setError(''); setState('processing')
    try { const r = await sendMessage(text); setReply(r); setState('speaking'); await voice.speak(r) }
    catch { setError('I could not answer that. Try again.'); setState('error'); busy.current = false; return }
    setState('idle'); busy.current = false
  }
  const toggleMic = () => {
    if (state === 'listening') return voice.stop()
    voice.cancelSpeech(); setError('')
    voice.start({
      onTranscript: (text, final) => { setHeard(text); if (final) ask(text) },
      onState: (s) => { if (!busy.current) setState(s) },
      onError: (e) => { setError(e.message); setState('error') } })
  }
  useEffect(() => { if (!open) { voice.stop(); voice.cancelSpeech(); setState('idle'); busy.current = false } }, [open])
  if (!open) return null
  const listening = state === 'listening'
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center sm:items-center" role="dialog" aria-modal="true" aria-label="Voice assistant">
      <div className="absolute inset-0 bg-black/40" onClick={onClose} />
      <div className="relative w-full max-w-md rounded-t-3xl bg-paper p-6 sm:rounded-3xl">
        <button onClick={onClose} aria-label="Close" className="absolute right-4 top-4 rounded-lg p-1 hover:bg-sage-100"><X size={20} /></button>
        <p className="font-display text-lg font-semibold">Ask Duka AI</p>
        <p className="mt-1 text-sm text-mute" aria-live="polite">{labels[state]}</p>
        <div className="my-6 flex justify-center">
          <div className="relative">
            {listening && <span className="absolute inset-0 animate-ping rounded-full bg-forest-500/30" />}
            <button onClick={toggleMic} aria-label={listening ? 'Stop listening' : 'Start listening'}
              className={`relative flex h-20 w-20 items-center justify-center rounded-full text-white transition-colors ${listening ? 'bg-bad' : 'bg-forest-600 hover:bg-forest-700'}`}>
              {listening ? <Square size={26} /> : <Mic size={30} />}</button>
          </div>
        </div>
        {heard && <p className="rounded-xl bg-sage-100 px-4 py-2 text-sm">{heard}</p>}
        {reply && <p className="mt-3 rounded-xl border border-sage-200 bg-white px-4 py-3 text-sm">{reply}</p>}
        {error && <p className="mt-3 text-sm text-bad">{error}</p>}
        {!voice.isSupported() && <p className="mt-3 text-xs text-mute">Voice input is not available in this browser. Type below instead.</p>}
        <div className="mt-4 flex flex-wrap gap-2">{prompts.map((p) => (
          <button key={p} onClick={() => ask(p)} className="rounded-full border border-sage-300 px-3 py-1 text-xs hover:bg-sage-100">{p}</button>))}</div>
        <div className="mt-4 flex gap-2">
          <input value={typed} onChange={(e) => setTyped(e.target.value)} onKeyDown={(e) => { if (e.key === 'Enter') { ask(typed); setTyped('') } }}
            placeholder="Or type a question" aria-label="Type a question" className="min-w-0 flex-1 rounded-lg border border-sage-300 bg-white px-3 py-2 text-sm" />
          <button onClick={() => { ask(typed); setTyped('') }} aria-label="Send" className="rounded-lg bg-forest-600 px-3 text-white hover:bg-forest-700"><Send size={16} /></button>
        </div>
      </div>
    </div>)
}
