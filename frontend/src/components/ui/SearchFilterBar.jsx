import React from 'react'
import Icon from './Icon.jsx'

const FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'action', label: 'Needs action' },
  { id: 'urgent', label: 'Urgent' },
  { id: 'review', label: 'Needs review' },
  { id: 'processed', label: 'Processed' },
]

// One search box filters replies and blocked mail; the chips filter the
// replies feed by state.
export default function SearchFilterBar({ search, onSearch, filter, onFilter }) {
  return (
    <section className="search-bar" aria-label="Search and filters">
      <div className="search-row">
        <Icon name="search" size={16} className="search-icon" />
        <input
          className="field search-input"
          type="search"
          placeholder="Search replies and blocked mail…"
          value={search}
          onChange={(e) => onSearch(e.target.value)}
          aria-label="Search replies and blocked mail"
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
