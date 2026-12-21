import React from 'react'

const TERMS = [
  ['Prior authorization', 'Permission an insurer requires before it pays for a medicine, test, or procedure.'],
  ['Formulary', 'The list of medicines an insurance plan covers.'],
  ['Denial', 'The insurer says no to a request. Many denials can be appealed.'],
  ['Appeal', 'A formal request asking the insurer to review a denial again.'],
  ['Explanation of benefits (EOB)', 'A statement that shows what was billed, what insurance paid, and what you may owe.'],
  ['Copay', 'A fixed amount you pay for a medicine or visit.'],
  ['Deductible', 'The amount you pay before insurance starts to pay.'],
  ['Referral', 'A note from your doctor that allows you to see a specialist.'],
  ['In-network', 'A doctor, pharmacy, or hospital that has a contract with your plan.'],
  ['Step therapy', 'A rule that asks you to try a cheaper medicine first.'],
  ['Generic vs. brand', 'A generic medicine has the same active ingredient as the brand name and usually costs less.'],
  ['Records release', 'A written request to send medical records from one provider to another.'],
]

// Plain-English glossary — supports "translate, never diagnose".
export default function Glossary() {
  return (
    <section className="section">
      <h2>Plain-English glossary</h2>
      <p className="section-note">
        The words insurers use, translated. Advocate explains paperwork; it never diagnoses.
      </p>
      <dl className="glossary-grid">
        {TERMS.map(([term, definition]) => (
          <div key={term} className="glossary-item">
            <dt>{term}</dt>
            <dd>{definition}</dd>
          </div>
        ))}
      </dl>
    </section>
  )
}
