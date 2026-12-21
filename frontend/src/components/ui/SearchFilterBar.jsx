import React from 'react'

const FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'action', label: 'Needs action' },
  { id: 'urgent', label: 'Urgent' },
  { id: 'review', label: 'Needs review' },
  { id: 'processed', label: 'Processed' },
]

// One search box filters drafts, replies, blocked mail, and timeline events.
// The chips filter the replies feed by state.
export default function SearchFilterBar({ search, onSearch, filter, onFilter }) {
  return (
    <section className="search-bar" aria-label="Search and filters">
      <div className="search-row">
        <span className="search-icon" aria-hidden="true">⌕</span>
        <input
          className="field search-input"
          type="search"
          placeholder="Search drafts, replies, blocked mail, timeline…"
          value={search}
          onChange={(e) => onSearch(e.target.value)}
          aria-label="Search the dashboard"
        />
        {search && (
          <button type="button" className="btn btn-ghost btn-sm" onClick={() => onSearch('')}>
            Clear
          </button>
        )}
      </div>
      <div className="filter-chips" role="group" aria-label="Filter replies">
        {FILTERS.map((f) => (
          <button
            key={f.id}
            type="button"
            className={`filter-chip ${filter === f.id ? 'active' : ''}`}
            onClick={() => onFilter(f.id)}
            aria-pressed={filter === f.id}
          >
            {f.label}
          </button>
        ))}
      </div>
    </section>
  )
}
