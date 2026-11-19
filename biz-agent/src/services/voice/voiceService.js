import { browserProvider } from './browserProvider.js'
import { collabuteProvider } from './collabuteProvider.js'

const providers = { browser: browserProvider, collabute: collabuteProvider }
// Set VITE_VOICE_PROVIDER=collabute in .env to switch. Defaults to the browser.
const name = import.meta.env.VITE_VOICE_PROVIDER || 'browser'
const provider = providers[name] ?? browserProvider

export const voice = {
  name,
  isSupported: () => provider.isSupported(),
  // handlers: { onTranscript(text, isFinal), onState(state), onError(err) }
  start: (handlers) => provider.start(handlers),
  stop: () => provider.stop(),
  speak: (text) => provider.speak(text),
  cancelSpeech: () => provider.cancelSpeech?.(),
}
