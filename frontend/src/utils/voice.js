// Browser speech helpers for Kira's voice mode (Web Speech API – no extra libraries or keys).
// Speech recognition is available in Chrome, Edge and Safari; speech synthesis in all modern browsers.

const Recognition = typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : undefined

export const canListen = Boolean(Recognition)
export const canSpeak = typeof window !== 'undefined' && 'speechSynthesis' in window && 'SpeechSynthesisUtterance' in window

const DEVANAGARI = /[\u0900-\u097F]/

export function preferredLang() {
  const lang = (typeof navigator !== 'undefined' && navigator.language) || ''
  return lang.toLowerCase().startsWith('hi') ? 'hi-IN' : 'en-IN'
}

/**
 * Starts listening once. Calls onText(transcript, isFinal) while the user speaks and onEnd(finalText) when done.
 * Returns the recognizer so the caller can stop() or abort() it.
 */
export function listen({ onText, onEnd, onError }) {
  const rec = new Recognition()
  rec.lang = preferredLang()
  rec.interimResults = true
  rec.continuous = false
  rec.maxAlternatives = 1
  let finalText = ''
  rec.onresult = (e) => {
    let text = ''
    let isFinal = false
    for (let i = 0; i < e.results.length; i += 1) {
      text += e.results[i][0].transcript
      isFinal = e.results[i].isFinal
    }
    text = text.trim()
    if (isFinal) finalText = text
    onText(text, isFinal)
  }
  rec.onerror = (e) => onError(e.error)
  rec.onend = () => onEnd(finalText)
  rec.start()
  return rec
}

/** Turns a chat reply (with **bold**, bullets and ₹ amounts) into natural sentences for text-to-speech. */
export function speechText(text) {
  return String(text || '')
    .replace(/\*\*([^*]+)\*\*/g, '$1')
    .replace(/\b_([^_]+)_\b/g, '$1')
    .replace(/₹\s?([\d,]+(?:\.\d+)?)/g, '$1 rupees')
    .replace(/\s×\s/g, ' of ')
    .replace(/\s[–—]\s/g, ', ')
    .replace(/^\s*•\s*/gm, '')
    .replace(/≤/g, 'at most ')
}

function pickVoice(lang) {
  const voices = window.speechSynthesis.getVoices()
  const base = lang.split('-')[0]
  return (
    voices.find((v) => v.lang === lang) ||
    voices.find((v) => v.lang?.replace('_', '-') === lang) ||
    voices.find((v) => v.lang?.startsWith(base))
  )
}

export function stopSpeaking() {
  if (canSpeak) window.speechSynthesis.cancel()
}

/** Reads text aloud, replacing anything currently being spoken. */
export function speak(text, { onEnd } = {}) {
  if (!canSpeak) return
  stopSpeaking()
  const clean = speechText(text).trim()
  if (!clean) return
  const lang = DEVANAGARI.test(clean) ? 'hi-IN' : 'en-IN'
  const voice = pickVoice(lang)
  // Chrome stops long utterances after ~15 s, so speak sentence by sentence.
  const chunks = clean.split(/(?<=[.!?])\s+|\n+/).map((s) => s.trim()).filter(Boolean)
  chunks.forEach((chunk, i) => {
    const u = new SpeechSynthesisUtterance(chunk)
    u.lang = lang
    if (voice) u.voice = voice
    u.rate = 1.03
    if (i === chunks.length - 1 && onEnd) {
      u.onend = onEnd
      u.onerror = onEnd
    }
    window.speechSynthesis.speak(u)
  })
}
