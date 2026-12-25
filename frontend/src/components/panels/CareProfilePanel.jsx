import React, { useEffect, useState } from 'react'
import { api } from '../../api.js'
import LanguageSelect from '../LanguageSelect.jsx'

const EMPTY_PROFILE = {
  patient_name: '',
  plan: '',
  doctor: '',
  pharmacy: '',
  medications: '',
  notes: '',
  language: 'en',
}

const EMPTY_CONTACT = { name: '', role: 'other', address: '', phone: '' }
const ROLES = ['pharmacy', 'insurer', 'doctor', 'billing', 'other']

// Care profile feeds the LLM context when the goal form leaves context blank.
// Care team is the saved address book for pharmacies, insurers, and clinics.
export default function CareProfilePanel({ profile, contacts, onAction, notify, paused }) {
  const [form, setForm] = useState(EMPTY_PROFILE)
  const [saving, setSaving] = useState(false)
  const [profileError, setProfileError] = useState(null)
  const [profileMsg, setProfileMsg] = useState(null)
  const [contact, setContact] = useState(EMPTY_CONTACT)
  const [contactBusy, setContactBusy] = useState(false)
  const [contactError, setContactError] = useState(null)

  useEffect(() => {
    if (!profile) return
    setForm({
      patient_name: profile.patient_name || '',
      plan: profile.plan || '',
      doctor: profile.doctor || '',
      pharmacy: profile.pharmacy || '',
      medications: (profile.medications || []).join(', '),
      notes: profile.notes || '',
      language: profile.language || 'en',
    })
  }, [profile?.updated_at])

  const setField = (key) => (e) => setForm((prev) => ({ ...prev, [key]: e.target.value }))

  async function saveProfile(e) {
    e.preventDefault()
    if (saving) return
    setSaving(true)
    setProfileError(null)
    setProfileMsg(null)
    try {
      await api.updateProfile({
        ...form,
        medications: form.medications.split(',').map((m) => m.trim()).filter(Boolean),
      })
      setProfileMsg('Care profile saved')
      notify?.('Care profile saved')
      await onAction()
    } catch (err) {
      setProfileError(err.response?.data?.detail || 'Could not save the care profile.')
    } finally {
      setSaving(false)
    }
  }

  async function addContact(e) {
    e.preventDefault()
    if (contactBusy) return
    setContactError(null)
    if (!contact.name.trim() || !contact.address.trim()) {
      setContactError('Name and email address are required.')
      return
    }
    setContactBusy(true)
    try {
      await api.addContact(contact)
      setContact(EMPTY_CONTACT)
      notify?.('Contact added to the care team')
      await onAction()
    } catch (err) {
      setContactError(err.response?.data?.detail || 'Could not add the contact.')
    } finally {
      setContactBusy(false)
    }
  }

  async function removeContact(c) {
    setContactError(null)
    try {
      await api.deleteContact(c.id)
      notify?.('Contact removed')
      await onAction()
    } catch (err) {
      setContactError('Could not remove the contact.')
    }
  }

  const setContactField = (key) => (e) => setContact((prev) => ({ ...prev, [key]: e.target.value }))

  return (
    <section className="section">
      <h2>Care profile &amp; care team</h2>
      <p className="section-note">
        Saved once, used in every draft. Leave the goal context blank to use this profile.
      </p>

      <form className="profile-form" onSubmit={saveProfile}>
        <div className="profile-grid">
          <div>
            <label htmlFor="cp-name">Patient name</label>
            <input id="cp-name" className="field" value={form.patient_name} onChange={setField('patient_name')} />
          </div>
          <div>
            <label htmlFor="cp-plan">Insurance plan</label>
            <input id="cp-plan" className="field" value={form.plan} onChange={setField('plan')} />
          </div>
          <div>
            <label htmlFor="cp-doctor">Main doctor</label>
            <input id="cp-doctor" className="field" value={form.doctor} onChange={setField('doctor')} />
          </div>
          <div>
            <label htmlFor="cp-pharmacy">Pharmacy</label>
            <input id="cp-pharmacy" className="field" value={form.pharmacy} onChange={setField('pharmacy')} />
          </div>
          <div className="profile-wide">
            <label htmlFor="cp-meds">Medications (comma separated)</label>
            <input id="cp-meds" className="field" value={form.medications} onChange={setField('medications')} />
          </div>
          <div className="profile-wide">
            <label htmlFor="cp-notes">Notes</label>
            <input id="cp-notes" className="field" value={form.notes} onChange={setField('notes')} placeholder="e.g. Lives alone. Prefers phone calls after 5 PM." />
          </div>
          <LanguageSelect value={form.language} onChange={setField('language')} />
        </div>
        <div className="form-actions">
          <span className="section-note" style={{ margin: 0 }}>
            {profileMsg || (profile?.updated_at ? 'Profile loaded from your saved care record.' : 'No profile saved yet.')}
          </span>
          <button type="submit" className="btn btn-primary btn-sm" disabled={saving || paused}>
            {saving ? 'Saving…' : 'Save profile'}
          </button>
        </div>
        {profileError && <p className="form-error">{profileError}</p>}
      </form>

      <div className="team-block">
        <h3 className="panel-subtitle">Care team <span className="count">{contacts.length}</span></h3>
        {contacts.length === 0 ? (
          <p className="section-empty">No contacts saved yet.</p>
        ) : (
          <ul className="contact-list">
            {contacts.map((c) => (
              <li key={c.id} className="contact-item">
                <div>
                  <span className="contact-name">{c.name}</span>{' '}
                  <span className="badge badge-teal">{c.role}</span>
                  <div className="contact-address">
                    {c.address}{c.phone ? ` · ${c.phone}` : ''}
                  </div>
                </div>
                <button
                  type="button"
                  className="btn btn-ghost btn-sm"
                  onClick={() => removeContact(c)}
                  disabled={paused}
                  aria-label={`Remove contact ${c.name}`}
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
        )}
        <form className="contact-form" onSubmit={addContact}>
          <input className="field" placeholder="Name" value={contact.name} onChange={setContactField('name')} aria-label="Contact name" />
          <select className="field" value={contact.role} onChange={setContactField('role')} aria-label="Contact role">
            {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
          </select>
          <input className="field" type="email" placeholder="Email address" value={contact.address} onChange={setContactField('address')} aria-label="Contact email" />
          <input className="field" placeholder="Phone (optional)" value={contact.phone} onChange={setContactField('phone')} aria-label="Contact phone" />
          <button type="submit" className="btn btn-primary btn-sm" disabled={contactBusy || paused}>
            {contactBusy ? 'Adding…' : 'Add contact'}
          </button>
        </form>
        {contactError && <p className="form-error">{contactError}</p>}
      </div>
    </section>
  )
}
