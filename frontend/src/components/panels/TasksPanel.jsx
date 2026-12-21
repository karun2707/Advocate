import React, { useState } from 'react'
import { api } from '../../api.js'

// Caregiver to-do list. Actionable replies add a task automatically.
export default function TasksPanel({ tasks, onAction, notify, paused }) {
  const [newTitle, setNewTitle] = useState('')
  const [busyId, setBusyId] = useState(null)
  const [error, setError] = useState(null)

  const sorted = [...tasks].sort((a, b) => {
    if (a.done !== b.done) return a.done ? 1 : -1
    return (a.created_at || '').localeCompare(b.created_at || '')
  })
  const openCount = tasks.filter((t) => !t.done).length

  async function toggle(task) {
    if (busyId) return
    setBusyId(task.id)
    setError(null)
    try {
      await api.updateTask(task.id, { done: !task.done })
      notify?.(task.done ? 'Task reopened' : 'Task marked done')
      await onAction()
    } catch (e) {
      setError('Could not update the task. Try again.')
    } finally {
      setBusyId(null)
    }
  }

  async function remove(task) {
    if (busyId) return
    setBusyId(task.id)
    setError(null)
    try {
      await api.deleteTask(task.id)
      notify?.('Task removed')
      await onAction()
    } catch (e) {
      setError('Could not remove the task. Try again.')
    } finally {
      setBusyId(null)
    }
  }

  async function add(e) {
    e.preventDefault()
    if (!newTitle.trim() || busyId) return
    setBusyId('new')
    setError(null)
    try {
      await api.createTask(newTitle.trim())
      setNewTitle('')
      notify?.('Task added')
      await onAction()
    } catch (e2) {
      setError(e2.response?.data?.detail || 'Could not add the task.')
    } finally {
      setBusyId(null)
    }
  }

  return (
    <section className="section">
      <h2>
        To-do list <span className="count">{openCount} open</span>
      </h2>
      <p className="section-note">
        Action-needed replies create a task here automatically. Check it off when it is done.
      </p>
      {sorted.length === 0 ? (
        <p className="section-empty">No tasks yet. Add one below.</p>
      ) : (
        <ul className="task-list">
          {sorted.map((task) => (
            <li key={task.id} className={`task-item ${task.done ? 'done' : ''}`}>
              <label className="task-label">
                <input
                  type="checkbox"
                  checked={task.done}
                  onChange={() => toggle(task)}
                  disabled={busyId === task.id || paused}
                />
                <span>
                  <span className="task-title">{task.title}</span>
                  {task.detail && <span className="task-detail">{task.detail}</span>}
                </span>
              </label>
              <button
                type="button"
                className="btn btn-ghost btn-sm"
                onClick={() => remove(task)}
                disabled={busyId === task.id || paused}
                aria-label={`Remove task: ${task.title}`}
              >
                Remove
              </button>
            </li>
          ))}
        </ul>
      )}
      <form className="task-add" onSubmit={add}>
        <input
          className="field"
          placeholder="Add a task, e.g. Call the pharmacy about the refill"
          value={newTitle}
          onChange={(e) => setNewTitle(e.target.value)}
          maxLength={300}
        />
        <button type="submit" className="btn btn-primary btn-sm" disabled={!newTitle.trim() || busyId === 'new' || paused}>
          {busyId === 'new' ? 'Adding…' : 'Add task'}
        </button>
      </form>
      {error && <p className="form-error">{error}</p>}
    </section>
  )
}
