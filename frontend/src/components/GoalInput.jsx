import React, { useState } from 'react'
import { api } from '../api.js'

// 4.2 GoalInput — the caregiver's primary interaction point.
// Manages its own form state; calls refresh() from App on success.
export default function GoalInput({ onSubmitted, paused }) {
  const [description, setDescription] = useState('')
  const [patientContext, setPatientContext] = useState('')
  const [localLoading, setLocalLoading] = useState(false)
  const [localError, setLocalError] = useState(null)
  const [lastQuestion, setLastQuestion] = useState(null)

  async function handleSubmit(e) {
    e.preventDefault()
    if (localLoading) return
    if (!description.trim()) {
      setLocalError('Please describe what you need')
      return
    }
    if (paused) {
      setLocalError('Advocate is paused — cannot create drafts')
      return
    }
    setLocalLoading(true)
    setLocalError(null)
    setLastQuestion(null)
    try {
      await api.submitGoal(description, patientContext)
      await onSubmitted()       // new draft cards appear immediately
      setDescription('')       // clear only on success
      setPatientContext('')
    } catch (e) {
      const status = e.response?.status
      const detail = e.response?.data?.detail
      if (status === 400 && typeof detail === 'string') {
        if (detail.includes('parse')) {
          setLocalError("Advocate couldn't process this goal — try rephrasing it")
        } else if (detail.startsWith('Description')) {
          setLocalError(detail)  // server-side validation (too long, etc.)
        } else {
          setLastQuestion(detail) // LLM uncertainty — keep description for refinement
        }
      } else {
        setLocalError('Something went wrong — please try again')
      }
    } finally {
      setLocalLoading(false)
    }
  }

  return (
    <section style={{ background: '#f0f9ff', border: '1px solid #e5e7eb', borderRadius: 8, padding: 16, marginBottom: 24 }}>
      <h2 style={{ fontSize: 16, fontWeight: 600, margin: '0 0 12px' }}>New Goal</h2>
      <form onSubmit={handleSubmit}>
        <textarea
          rows={3}
          style={{ width: '100%', boxSizing: 'border-box', fontFamily: 'inherit', fontSize: 14, padding: 8, borderRadius: 6, border: '1px solid #d1d5db' }}
          placeholder="e.g. Dad's pharmacy says the metformin refill needs a prior auth from his cardiologist. Can you handle this?"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        <input
          style={{ width: '100%', boxSizing: 'border-box', fontFamily: 'inherit', fontSize: 14, padding: 8, borderRadius: 6, border: '1px solid #d1d5db', marginTop: 8 }}
          placeholder="e.g. Medicare Advantage, cardiologist Dr. Chen at Toronto General, Shoppers Drug Mart pharmacy"
          value={patientContext}
          onChange={(e) => setPatientContext(e.target.value)}
        />
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: 10 }}>
          <button
            type="submit"
            disabled={localLoading || paused || !description.trim()}
            title={paused ? 'New goals cannot be submitted while paused' : ''}
            style={{
              background: paused ? '#9ca3af' : '#2563eb',
              color: '#fff',
              border: 'none',
              borderRadius: 8,
              padding: '8px 16px',
              fontSize: 14,
              fontWeight: 600,
              cursor: paused || localLoading || !description.trim() ? 'not-allowed' : 'pointer',
            }}
          >
            {paused ? 'Advocate is paused' : localLoading ? 'Drafting…' : 'Draft emails →'}
          </button>
        </div>
      </form>

      {localError && <p style={{ color: '#dc2626', fontSize: 13, margin: '8px 0 0' }}>{localError}</p>}

      {/* Rule 5 made visible: uncertainty is a question, not an error. */}
      {lastQuestion && (
        <div style={{ background: '#eff6ff', border: '1px solid #93c5fd', borderRadius: 8, padding: 12, marginTop: 10 }}>
          <p style={{ margin: 0, fontSize: 14, fontWeight: 600, color: '#1d4ed8' }}>💬 Advocate needs more information:</p>
          <p style={{ margin: '6px 0', fontSize: 14, fontStyle: 'italic' }}>“{lastQuestion}”</p>
          <p style={{ margin: 0, fontSize: 13, color: '#666' }}>
            Update your goal description above to include this detail, then resubmit.
          </p>
        </div>
      )}
    </section>
  )
}
