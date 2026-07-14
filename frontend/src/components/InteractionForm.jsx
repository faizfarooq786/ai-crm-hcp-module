import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { api } from '../api'
import {
  addListItem,
  removeListItem,
  resetForm,
  setField,
  setSaved,
  setSaving,
} from '../store/formSlice'
import { fetchInteractions } from '../store/interactionsSlice'

const SENTIMENTS = [
  { value: 'Positive', emoji: '😊' },
  { value: 'Neutral', emoji: '😐' },
  { value: 'Negative', emoji: '😟' },
]

const AI_SUGGESTED_FOLLOWUPS = [
  'Schedule follow-up meeting in 2 weeks',
  'Send Product X Phase III PDF',
  'Add HCP to advisory board invite list',
]

function ListField({ label, field, addLabel, emptyText, icon }) {
  const dispatch = useDispatch()
  const items = useSelector((state) => state.form[field])
  const [adding, setAdding] = useState(false)
  const [value, setValue] = useState('')

  const commit = () => {
    dispatch(addListItem({ field, value }))
    setValue('')
    setAdding(false)
  }

  return (
    <div className="subsection">
      <div className="subsection-header">
        <h4>{label}</h4>
        <button type="button" className="btn-outline" onClick={() => setAdding(true)}>
          {icon} {addLabel}
        </button>
      </div>
      {items.length === 0 && !adding && <p className="muted">{emptyText}</p>}
      {items.length > 0 && (
        <div className="chips">
          {items.map((item, i) => (
            <span className="chip" key={`${item}-${i}`}>
              {item}
              <button
                type="button"
                aria-label={`Remove ${item}`}
                onClick={() => dispatch(removeListItem({ field, index: i }))}
              >
                ×
              </button>
            </span>
          ))}
        </div>
      )}
      {adding && (
        <div className="inline-add">
          <input
            autoFocus
            value={value}
            placeholder="Type a name and press Enter..."
            onChange={(e) => setValue(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && commit()}
          />
          <button type="button" className="btn-primary" onClick={commit}>
            Add
          </button>
        </div>
      )}
    </div>
  )
}

export default function InteractionForm() {
  const dispatch = useDispatch()
  const form = useSelector((state) => state.form)
  const hcps = useSelector((state) => state.interactions.hcps)
  const [error, setError] = useState('')

  const set = (field) => (e) => dispatch(setField({ field, value: e.target.value }))

  const handleSave = async () => {
    setError('')
    if (!form.hcp_name.trim()) {
      setError('HCP Name is required.')
      return
    }
    dispatch(setSaving(true))
    const payload = {
      hcp_name: form.hcp_name,
      interaction_type: form.interaction_type,
      date: form.date,
      time: form.time,
      attendees: form.attendees,
      topics: form.topics,
      materials_shared: form.materials_shared.join(', '),
      samples_distributed: form.samples_distributed.join(', '),
      sentiment: form.sentiment,
      outcomes: form.outcomes,
      follow_up_actions: form.follow_up_actions,
    }
    try {
      const saved = form.id
        ? await api.updateInteraction(form.id, payload)
        : await api.createInteraction(payload)
      dispatch(
        setSaved({
          id: saved.id,
          message: form.id
            ? `Interaction #${saved.id} updated successfully.`
            : `Interaction #${saved.id} logged successfully.`,
        })
      )
      dispatch(fetchInteractions())
    } catch (err) {
      dispatch(setSaving(false))
      setError(err.message)
    }
  }

  return (
    <section className="card form-card">
      <h3 className="card-title">Interaction Details</h3>

      <div className="grid-2">
        <div className="field">
          <label htmlFor="hcp_name">HCP Name</label>
          <input
            id="hcp_name"
            list="hcp-options"
            placeholder="Search or select HCP..."
            value={form.hcp_name}
            onChange={set('hcp_name')}
          />
          <datalist id="hcp-options">
            {hcps.map((h) => (
              <option key={h.id} value={h.name}>
                {h.specialty} — {h.hospital}
              </option>
            ))}
          </datalist>
        </div>
        <div className="field">
          <label htmlFor="interaction_type">Interaction Type</label>
          <select id="interaction_type" value={form.interaction_type} onChange={set('interaction_type')}>
            <option>Meeting</option>
            <option>Call</option>
            <option>Email</option>
            <option>Conference</option>
            <option>Virtual Detail</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="date">Date</label>
          <input id="date" type="date" value={form.date} onChange={set('date')} />
        </div>
        <div className="field">
          <label htmlFor="time">Time</label>
          <input id="time" type="time" value={form.time} onChange={set('time')} />
        </div>
      </div>

      <div className="field">
        <label htmlFor="attendees">Attendees</label>
        <input
          id="attendees"
          placeholder="Enter names or search..."
          value={form.attendees}
          onChange={set('attendees')}
        />
      </div>

      <div className="field">
        <label htmlFor="topics">Topics Discussed</label>
        <textarea
          id="topics"
          rows={3}
          placeholder="Enter key discussion points..."
          value={form.topics}
          onChange={set('topics')}
        />
        <button
          type="button"
          className="link-btn"
          onClick={() =>
            alert('Voice note summarization is a roadmap feature (requires HCP consent capture).')
          }
        >
          🎙 Summarize from Voice Note (Requires Consent)
        </button>
      </div>

      <h3 className="card-title">Materials Shared / Samples Distributed</h3>
      <ListField
        label="Materials Shared"
        field="materials_shared"
        addLabel="Search/Add"
        emptyText="No materials added."
        icon="🔍"
      />
      <ListField
        label="Samples Distributed"
        field="samples_distributed"
        addLabel="Add Sample"
        emptyText="No samples added."
        icon="＋"
      />

      <div className="field">
        <label>Observed/Inferred HCP Sentiment</label>
        <div className="sentiment-row">
          {SENTIMENTS.map(({ value, emoji }) => (
            <label key={value} className="sentiment-option">
              <input
                type="radio"
                name="sentiment"
                value={value}
                checked={form.sentiment === value}
                onChange={set('sentiment')}
              />
              <span>
                {emoji} {value}
              </span>
            </label>
          ))}
        </div>
      </div>

      <div className="field">
        <label htmlFor="outcomes">Outcomes</label>
        <textarea
          id="outcomes"
          rows={2}
          placeholder="Key outcomes or agreements..."
          value={form.outcomes}
          onChange={set('outcomes')}
        />
      </div>

      <div className="field">
        <label htmlFor="follow_up_actions">Follow-up Actions</label>
        <textarea
          id="follow_up_actions"
          rows={2}
          placeholder="Enter next steps or tasks..."
          value={form.follow_up_actions}
          onChange={set('follow_up_actions')}
        />
        <div className="suggestions">
          <span className="suggestions-title">AI Suggested Follow-ups:</span>
          {AI_SUGGESTED_FOLLOWUPS.map((s) => (
            <button
              key={s}
              type="button"
              className="link-btn"
              onClick={() => dispatch(setField({ field: 'follow_up_actions', value: s }))}
            >
              + {s}
            </button>
          ))}
        </div>
      </div>

      {error && <p className="form-error">{error}</p>}
      {form.savedMessage && <p className="form-success">✅ {form.savedMessage}</p>}

      <div className="form-actions">
        <button type="button" className="btn-outline" onClick={() => dispatch(resetForm())}>
          Clear
        </button>
        <button type="button" className="btn-primary" disabled={form.saving} onClick={handleSave}>
          {form.saving ? 'Saving...' : form.id ? `Update Interaction #${form.id}` : 'Log Interaction'}
        </button>
      </div>
    </section>
  )
}
