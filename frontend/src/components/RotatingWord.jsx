import { useEffect, useState } from 'react'

export const prefersReducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches

/** Cycles through `words` with an animated entrance; screen readers only hear the first word. */
export default function RotatingWord({ words, interval = 2600 }) {
  const [index, setIndex] = useState(0)
  useEffect(() => {
    if (prefersReducedMotion()) return undefined
    const timer = setInterval(() => setIndex((n) => (n + 1) % words.length), interval)
    return () => clearInterval(timer)
  }, [words.length, interval])
  return (
    <span className="rotator">
      <span className="sr-only">{words[0]}</span>
      <span key={index} className="rotator-word" aria-hidden="true">
        {words[index]}
      </span>
    </span>
  )
}
