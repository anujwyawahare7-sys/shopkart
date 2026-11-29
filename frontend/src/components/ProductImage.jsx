import { useState } from 'react'
import { assetUrl } from '../api/client'

const COLORS = ['#ffe4d6', '#dbeafe', '#dcfce7', '#fef3c7', '#ede9fe', '#fce7f3', '#e0f2fe']

export default function ProductImage({ src, name = '', className = '' }) {
  const [failed, setFailed] = useState(false)
  const url = assetUrl(src)
  if (url && !failed) {
    return <img className={`product-img ${className}`} src={url} alt={name} loading="lazy" onError={() => setFailed(true)} />
  }
  const color = COLORS[(name.charCodeAt(0) || 0) % COLORS.length]
  return (
    <div className={`product-img placeholder ${className}`} style={{ background: color }} aria-label={name}>
      <span>{name.slice(0, 1).toUpperCase() || '?'}</span>
    </div>
  )
}
