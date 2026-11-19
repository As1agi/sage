// Collabute AI voice provider. Same interface as browserProvider.
// Keys must NOT live in the frontend. Call your backend, which holds the Collabute
// credentials and returns a short-lived session token or signed URL.
const BASE = import.meta.env.VITE_API_BASE_URL

export const collabuteProvider = {
  isSupported: () => !!BASE,
  async start({ onTranscript, onState, onError }) {
    try {
      onState?.('processing')
      // TODO: 1) ask your backend for a Collabute session (token / URL)
      // TODO: 2) open Collabute's stream (WebSocket / SDK) using that token
      // TODO: 3) pipe mic audio in; on each transcript call onTranscript(text, isFinal)
      throw new Error('Collabute provider not implemented yet')
    } catch (err) { onState?.('error'); onError?.(err) }
  },
  stop() { /* TODO: close the Collabute stream and release the mic */ },
  async speak(text) { /* TODO: play Collabute TTS audio, or fall back to browser TTS */ },
  cancelSpeech() { /* TODO: interrupt playback */ },
}
