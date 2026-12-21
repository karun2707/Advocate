import React from 'react'

// Small confirmation messages after caregiver actions. Auto-dismissed by App.
export default function ToastHost({ toasts }) {
  if (!toasts || toasts.length === 0) return null
  return (
    <div className="toast-host" role="status" aria-live="polite">
      {toasts.map((t) => (
        <div key={t.id} className={`toast toast-${t.kind || 'info'}`}>
          {t.message}
        </div>
      ))}
    </div>
  )
}
