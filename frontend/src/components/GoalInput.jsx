import React, { useState } from 'react'
import { api } from '../api.js'

const FALLBACK_TEMPLATES = [
  {
    id: 'prior_auth',
    label: 'Prior authorization',
    description: "Dad's pharmacy says the metformin refill needs a prior auth from his cardiologist. Can you handle this?",
    patient_context: 'Medicare Advantage · cardiologist Dr. Chen at Toronto General · Shoppers Drug Mart pharmacy',
    goal_type: 'prior_auth',
  },
  {
    id: 'appointment',
    label: 'Appointment confirmation',
    description: "Confirm Dad's cardiology appointment next Tuesday and ask what records to bring.",
    patient_context: 'Dr. Chen at Toronto General',
    goal_type: 'appointment',
  },
  {
    id: 'records',
    label: 'Records release',
    description: "Request a copy of Dad's recent lab records to share with his new doctor.",
    patient_context: 'Toronto General Hospital · Dr. Chen',
    goal_type: 'records',
  },
]

// The caregiver's primary interaction point.
export default function GoalInput({ onSubmitted, paused, templates, notify }) {
  const examples = templates && templates.length > 0 ? templates : FALLBACK_TEMPLATES
  const [description, setDescription] = useState('')
  const [patientContext, setPatientContext] = useState('')
  const [goalType, setGoalType] = useState('auto')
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
      const res = await api.submitGoal(description, patientContext, goalType)
      const count = res?.drafts?.length || 1
      notify?.(`${count} draft${count > 1 ? 's' : ''} ready for your approval`)
      await onSubmitted()
      setDescription('')
      setPatientContext('')
      setGoalType('auto')
    } catch (e) {
      const status = e.response?.status
      const detail = e.response?.data?.detail
      if (status === 400 && typeof detail === 'string') {
        if (detail.includes('parse')) {
          setLocalError("Advocate couldn't process this goal — try rephrasing it")
        } else if (
          detail.startsWith('Goal') ||
          detail.startsWith('Draft') ||
          detail.includes('Unknown goal type') ||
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
    setPatientContext(ex.patient_context || '')
    setGoalType(ex.goal_type || 'auto')
    setLocalError(null)
    setLastQuestion(null)
  }

  return (
    <section className="section sc-goal">
      <h2>New goal</h2>
      {!description && (
        <div className="examples">
          {examples.map((ex) => (
            <button key={ex.id || ex.label} type="button" className="example-chip" onClick={() => applyExample(ex)}>
              {ex.label}
            </button>
          ))}
        </div>
      )}
      <form onSubmit={handleSubmit}>
        <label htmlFor="goal-description" className="sr-only">What do you need help with?</label>
        <textarea
          id="goal-description"
          className="field"
          rows={3}
          placeholder="e.g. Dad's pharmacy says the metformin refill needs a prior auth from his cardiologist. Can you handle this?"
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
        <div className="form-row">
          <label htmlFor="patient-context" className="sr-only">Patient context (optional)</label>
          <input
            id="patient-context"
            className="field"
            aria-label="Patient context (optional). Leave blank to use your saved care profile."
            placeholder="e.g. Medicare Advantage · cardiologist Dr. Chen at Toronto General · Shoppers Drug Mart pharmacy (blank uses your care profile)"
            value={patientContext}
            onChange={(e) => setPatientContext(e.target.value)}
          />
        </div>
        <div className="form-actions">
          <label className="goal-type-label">
            Request type
            <select
              className="field goal-type-select"
              value={goalType}
              onChange={(e) => setGoalType(e.target.value)}
              aria-label="Request type"
            >
              <option value="auto">Auto — pick the best type</option>
              {examples.map((ex) => (
                <option key={ex.id || ex.label} value={ex.goal_type}>{ex.label}</option>
              ))}
            </select>
          </label>
          <button
            type="submit"
            className="btn btn-primary"
            disabled={localLoading || paused || !description.trim()}
            title={paused ? 'New goals cannot be submitted while paused' : ''}
          >
            {paused ? 'Advocate is paused' : localLoading ? 'Drafting…' : 'Draft emails →'}
          </button>
        </div>
        <p className="section-note" style={{ margin: '8px 0 0' }}>
          Advocate drafts. You approve. Nothing sends on its own.
        </p>
      </form>

      {localError && <p className="form-error" role="alert">{localError}</p>}

      {lastQuestion && (
        <div className="uncertain-box" role="status" aria-live="polite">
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
