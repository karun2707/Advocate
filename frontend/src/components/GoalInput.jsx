import React, { useState } from 'react'
import { api } from '../api.js'

const EXAMPLES = [
  {
    label: 'Prior auth for refill',
    description: "Dad's pharmacy says the metformin refill needs a prior auth from his cardiologist. Can you handle this?",
    context: 'Medicare Advantage, cardiologist Dr. Chen at Toronto General, Shoppers Drug Mart pharmacy',
  },
  {
    label: 'Appointment confirmation',
    description: "Confirm Dad's cardiology appointment next Tuesday and ask what records to bring.",
    context: 'Dr. Chen at Toronto General',
  },
  {
    label: 'Records release',
    description: "Request a copy of Dad's recent lab records to share with his new doctor.",
    context: 'Toronto General Hospital, Dr. Chen',
  },
]

// The caregiver's primary interaction point.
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
      await onSubmitted()
      setDescription('')
      setPatientContext('')
    } catch (e) {
      const status = e.response?.status
      const detail = e.response?.data?.detail
      if (status === 400 && typeof detail === 'string') {
        if (detail.includes('parse')) {
          setLocalError("Advocate couldn't process this goal — try rephrasing it")
        } else if (
          detail.startsWith('Goal') ||
          detail.startsWith('Draft') ||
          detail.includes('invalid') ||
          detail.includes('too long')
        ) {
          setLocalError(detail)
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

  function applyExample(ex) {
    setDescription(ex.description)
    setPatientContext(ex.context)
    setLocalError(null)
    setLastQuestion(null)
  }

  return (
    <section className="section">
      <h2>New goal</h2>
      {!description && (
        <div className="examples">
          {EXAMPLES.map((ex) => (
            <button key={ex.label} type="button" className="example-chip" onClick={() => applyExample(ex)}>
              {ex.label}
            </button>
          ))}
        </div>
      )}
      <form onSubmit={handleSubmit}>
        <textarea
          className="field"
          rows={3}
          placeholder="e.g. Dad's pharmacy says the metformin refill needs a prior auth from his cardiologist. Can you handle this?"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        <div className="form-row">
          <input
            className="field"
            placeholder="e.g. Medicare Advantage · cardiologist Dr. Chen at Toronto General · Shoppers Drug Mart pharmacy"
            value={patientContext}
            onChange={(e) => setPatientContext(e.target.value)}
          />
        </div>
        <div className="form-actions">
          <span className="section-note" style={{ margin: 0 }}>
            Advocate drafts. You approve. Nothing sends on its own.
          </span>
          <button
            type="submit"
            className="btn btn-primary"
            disabled={localLoading || paused || !description.trim()}
            title={paused ? 'New goals cannot be submitted while paused' : ''}
          >
            {paused ? 'Advocate is paused' : localLoading ? 'Drafting…' : 'Draft emails →'}
          </button>
        </div>
      </form>

      {localError && <p className="form-error">{localError}</p>}

      {lastQuestion && (
        <div className="uncertain-box">
          <p><strong>Advocate needs more information:</strong></p>
          <p style={{ fontStyle: 'italic', margin: '4px 0' }}>“{lastQuestion}”</p>
          <p style={{ color: '#5b6b7a' }}>
            Update your goal description above to include this detail, then resubmit.
          </p>
        </div>
      )}
    </section>
  )
}
