import { createSlice } from '@reduxjs/toolkit'

const emptyForm = {
  id: null,
  hcp_name: '',
  interaction_type: 'Meeting',
  date: new Date().toISOString().slice(0, 10),
  time: new Date().toTimeString().slice(0, 5),
  attendees: '',
  topics: '',
  materials_shared: [],
  samples_distributed: [],
  sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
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
  initialState: { ...emptyForm, saving: false, savedMessage: '' },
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
    // Bulk-populate the form from AI-extracted data (chat -> form sync)
    populateForm(state, action) {
      const { form_data: data, interaction_id: id } = action.payload
      if (!data) return
      state.id = id ?? state.id
      const map = {
        hcp_name: 'hcp_name',
        interaction_type: 'interaction_type',
        date: 'date',
        time: 'time',
        attendees: 'attendees',
        topics: 'topics',
        sentiment: 'sentiment',
        outcomes: 'outcomes',
        follow_up_actions: 'follow_up_actions',
      }
      for (const [key, field] of Object.entries(map)) {
        if (data[key]) state[field] = data[key]
      }
      if (data.materials_shared) state.materials_shared = toList(data.materials_shared)
      if (data.samples_distributed) state.samples_distributed = toList(data.samples_distributed)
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
      Object.assign(state, { ...emptyForm, saving: false, savedMessage: '' })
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
