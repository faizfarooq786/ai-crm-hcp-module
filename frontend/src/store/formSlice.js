import { createSlice } from '@reduxjs/toolkit'

const pad = (n) => String(n).padStart(2, '0')

// Factory (not a constant): local date/time, computed fresh on every reset
const makeEmptyForm = () => {
  const now = new Date()
  return {
    id: null,
    hcp_name: '',
    interaction_type: 'Meeting',
    date: `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`,
    time: `${pad(now.getHours())}:${pad(now.getMinutes())}`,
    attendees: '',
    topics: '',
    materials_shared: [],
    samples_distributed: [],
    sentiment: 'Neutral',
    outcomes: '',
    follow_up_actions: '',
  }
}

const toList = (value) =>
  Array.isArray(value)
    ? value
    : String(value || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean)

const formSlice = createSlice({
  name: 'form',
  initialState: { ...makeEmptyForm(), saving: false, savedMessage: '' },
  reducers: {
    setField(state, action) {
      const { field, value } = action.payload
      state[field] = value
      state.savedMessage = ''
    },
    addListItem(state, action) {
      const { field, value } = action.payload
      if (value.trim()) state[field].push(value.trim())
    },
    removeListItem(state, action) {
      const { field, index } = action.payload
      state[field].splice(index, 1)
    },
    // Bulk-populate the form from AI-extracted data (chat -> form sync) or the
    // Recent Interactions "Edit" button. Sources always send the full record,
    // so replace every field — merging would leave stale values behind.
    populateForm(state, action) {
      const { form_data: data, interaction_id: id } = action.payload
      if (!data) return
      state.id = id ?? state.id
      state.hcp_name = data.hcp_name || ''
      state.interaction_type = data.interaction_type || 'Meeting'
      state.date = data.date || ''
      state.time = data.time || ''
      state.attendees = data.attendees || ''
      state.topics = data.topics || ''
      state.sentiment = data.sentiment || 'Neutral'
      state.outcomes = data.outcomes || ''
      state.follow_up_actions = data.follow_up_actions || ''
      state.materials_shared = toList(data.materials_shared)
      state.samples_distributed = toList(data.samples_distributed)
      state.savedMessage = ''
    },
    setSaving(state, action) {
      state.saving = action.payload
    },
    setSaved(state, action) {
      state.savedMessage = action.payload.message
      state.id = action.payload.id ?? state.id
      state.saving = false
    },
    resetForm(state) {
      Object.assign(state, { ...makeEmptyForm(), saving: false, savedMessage: '' })
    },
  },
})

export const {
  setField,
  addListItem,
  removeListItem,
  populateForm,
  setSaving,
  setSaved,
  resetForm,
} = formSlice.actions
export default formSlice.reducer
