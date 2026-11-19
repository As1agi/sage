let rec = null
const SR = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition)

export const browserProvider = {
  isSupported: () => !!SR,
  start({ onTranscript, onState, onError }) {
    if (!SR) return onError?.(new Error('Speech recognition is not available in this browser. Type your message instead.'))
    rec = new SR()
    rec.lang = 'en-KE'
    rec.interimResults = true
    rec.onstart = () => onState?.('listening')
    rec.onresult = (e) => {
      const r = e.results[e.results.length - 1]
      onTranscript?.(r[0].transcript, r.isFinal)
    }
    rec.onerror = (e) => { onState?.('error'); onError?.(new Error(e.error)) }
    rec.onend = () => onState?.('idle')
    rec.start()
  },
  stop() { rec?.stop(); rec = null },
  speak(text) {
    return new Promise((resolve) => {
      if (!('speechSynthesis' in window)) return resolve()
      const u = new SpeechSynthesisUtterance(text)
      u.lang = 'en-KE'
      u.onend = resolve
      window.speechSynthesis.speak(u)
    })
  },
  cancelSpeech() { window.speechSynthesis?.cancel() },
}
