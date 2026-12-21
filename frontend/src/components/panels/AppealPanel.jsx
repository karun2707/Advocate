import React, { useState } from 'react'
import { api } from '../../api.js'

const EMPTY_APPEAL = {
  service: '',
  insurer: '',
  denial_reason: '',
  reference: '',
  deadline: '',
}

const SAMPLE_DENIAL =
  'Dear Member, your request for Metformin HCl ER was denied because it is not ' +
  'medically necessary without prior authorization. You may appeal within 60 days ' +
  'by writing to the Appeals Department. Reference: PA-10482.'

// 82% of denials are overturned on appeal, but fewer than 11% of patients appeal.
// This panel removes the two barriers: writing the appeal, and decoding the letter.
export default function AppealPanel({ onAction, notify, paused }) {
  const [appeal, setAppeal] = useState(EMPTY_APPEAL)
  const [appealBusy, setAppealBusy] = useState(false)
  const [appealError, setAppealError] = useState(null)
  const [letter, setLetter] = useState('')
  const [decoding, setDecoding] = useState(false)
  const [decodeError, setDecodeError] = useState(null)
  const [decoded, setDecoded] = useState(null)

  const setField = (key) => (e) => setAppeal((prev) => ({ ...prev, [key]: e.target.value }))

  async function submitAppeal(e) {
    e.preventDefault()
    if (appealBusy) return
    setAppealError(null)
    if (!appeal.service.trim() || !appeal.denial_reason.trim()) {
      setAppealError('Service or medication and denial reason are required.')
      return
    }
    setAppealBusy(true)
    try {
      await api.createAppeal(appeal)
      notify?.('Appeal letter drafted — review it in Pending approval')
      setAppeal(EMPTY_APPEAL)
      await onAction()
    } catch (err) {
      setAppealError(err.response?.data?.detail || 'Could not draft the appeal letter.')
    } finally {
      setAppealBusy(false)
    }
  }

  async function decode(e) {
    e.preventDefault()
    if (decoding) return
    setDecodeError(null)
    setDecoded(null)
    if (!letter.trim()) {
      setDecodeError('Paste the denial letter text first.')
      return
    }
    setDecoding(true)
    try {
      const result = await api.explainDenial(letter)
      setDecoded(result)
      notify?.('Denial letter explained')
      await onAction()
    } catch (err) {
      setDecodeError(err.response?.data?.detail || 'Could not explain this letter right now.')
    } finally {
      setDecoding(false)
    }
  }

  return (
    <section className="section">
      <h2>Appeals &amp; denial decoder</h2>
      <p className="section-note">
        Most denials are overturned on appeal. Advocate drafts the letter and explains the jargon.
      </p>

      <div className="appeal-grid">
        <form className="appeal-card" onSubmit={submitAppeal}>
          <h3 className="panel-subtitle">Draft an appeal letter</h3>
          <label htmlFor="ap-service">Service or medication</label>
          <input id="ap-service" className="field" placeholder="e.g. Metformin HCl ER" value={appeal.service} onChange={setField('service')} />
          <label htmlFor="ap-insurer">Insurer name or appeals email</label>
          <input id="ap-insurer" className="field" placeholder="e.g. Medicare Advantage or appeals@insurer.example" value={appeal.insurer} onChange={setField('insurer')} />
          <label htmlFor="ap-reason">Reason given for denial</label>
          <textarea id="ap-reason" className="field" rows={2} placeholder="e.g. Not medically necessary without prior authorization" value={appeal.denial_reason} onChange={setField('denial_reason')} />
          <div className="inline-fields">
            <div>
              <label htmlFor="ap-ref">Reference number</label>
              <input id="ap-ref" className="field" placeholder="Optional" value={appeal.reference} onChange={setField('reference')} />
            </div>
            <div>
              <label htmlFor="ap-deadline">Appeal deadline</label>
              <input id="ap-deadline" className="field" placeholder="Optional" value={appeal.deadline} onChange={setField('deadline')} />
            </div>
          </div>
          <div className="card-actions">
            <button type="submit" className="btn btn-primary btn-sm" disabled={appealBusy || paused}>
              {appealBusy ? 'Drafting…' : 'Draft appeal letter'}
            </button>
          </div>
          {appealError && <p className="form-error">{appealError}</p>}
        </form>

        <form className="appeal-card" onSubmit={decode}>
          <h3 className="panel-subtitle">Explain a denial letter</h3>
          <div className="examples">
            <button
              type="button"
              className="example-chip"
              onClick={() => { setLetter(SAMPLE_DENIAL); setDecodeError(null); setDecoded(null) }}
            >
              Fill sample denial letter
            </button>
          </div>
          <textarea
            className="field"
            rows={5}
            placeholder="Paste the text from the denial letter here. Advocate explains it in plain English — no medical advice."
            value={letter}
            onChange={(e) => setLetter(e.target.value)}
            aria-label="Denial letter text"
          />
          <div className="card-actions">
            <button type="submit" className="btn btn-primary btn-sm" disabled={decoding || paused}>
              {decoding ? 'Explaining…' : 'Explain this letter'}
            </button>
          </div>
          {decodeError && <p className="form-error">{decodeError}</p>}
        </form>
      </div>

      {decoded && (
        <div className="decoded-box">
          <div className="card-head">
            <strong>What this letter says</strong>
            <span className={`badge ${decoded.appeal_likely ? 'badge-green' : 'badge-amber'}`}>
              {decoded.appeal_likely ? 'Appeal likely' : 'Check options'}
            </span>
          </div>
          <p className="reply-summary">{decoded.plain_summary}</p>
          {decoded.terms?.length > 0 && (
            <>
              <p className="summary-subtitle">Terms explained</p>
              <dl className="decoded-terms">
                {decoded.terms.map((t) => (
                  <div key={t.term}>
                    <dt>{t.term}</dt>
                    <dd>{t.meaning}</dd>
                  </div>
                ))}
              </dl>
            </>
          )}
          {decoded.next_steps?.length > 0 && (
            <>
              <p className="summary-subtitle">Next steps</p>
              <ol className="decoded-steps">
                {decoded.next_steps.map((s, i) => <li key={i}>{s}</li>)}
              </ol>
            </>
          )}
        </div>
      )}
    </section>
  )
}
