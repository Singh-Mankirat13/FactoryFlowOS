import React from 'react'

export function BrandEmblem({ className = 'w-7 h-7' }) {
  return (
    <svg
      viewBox="0 0 36 36"
      fill="none"
      className={className}
      aria-hidden="true"
    >
      <polygon
        points="18,2 32,10 32,26 18,34 4,26 4,10"
        stroke="#BFD5E8"
        strokeWidth="1.5"
        fill="#1D2126"
      />
      <polygon
        points="18,8 26,13 26,23 18,28 10,23 10,13"
        stroke="#627383"
        strokeWidth="1.2"
        fill="#15181A"
      />
      <path d="M14 18H22M18 14V22" stroke="#E8F0F5" strokeWidth="1.6" />
    </svg>
  )
}
