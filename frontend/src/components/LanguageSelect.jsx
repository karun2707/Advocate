import React from 'react'

// Caregiver summary language. Text only: the security gate, approval,
// and urgent alerts do not change.
export const SUMMARY_LANGUAGES = [
  { code: 'en', label: 'English' },
  { code: 'es', label: 'Spanish (Español)' },
]

export default function LanguageSelect({ value, onChange, id = 'cp-language' }) {
  return (
    <div>
      <label htmlFor={id}>Reply summary language</label>
      <select id={id} className="field" value={value || 'en'} onChange={onChange}>
        {SUMMARY_LANGUAGES.map((lang) => (
          <option key={lang.code} value={lang.code}>
            {lang.label}
          </option>
        ))}
      </select>
      <p className="section-note" style={{ margin: '4px 0 0' }}>
        Text only. The security gate, approval, and urgent alerts do not change.
        Spanish uses a fixed word map, not a translator.
      </p>
    </div>
  )
}
