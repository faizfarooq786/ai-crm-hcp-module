import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { api } from '../api'
import { populateForm } from './formSlice'
import { fetchInteractions } from './interactionsSlice'

export const sendChatMessage = createAsyncThunk(
  'chat/send',
  async (message, { getState, dispatch }) => {
    const { sessionId } = getState().chat
    const response = await api.chat(message, sessionId)
    if (response.form_data) {
      dispatch(populateForm(response))
      dispatch(fetchInteractions())
    }
    return response
  }
)

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    sessionId: `session-${Math.random().toString(36).slice(2, 10)}`,
    messages: [
      {
        role: 'assistant',
        kind: 'info',
        text: 'Log interaction details here (e.g., "Met Dr. Smith, discussed Prodo-X efficacy, positive sentiment, shared brochure") or ask for help.',
      },
    ],
    loading: false,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (state, action) => {
        state.loading = true
        state.messages.push({ role: 'user', text: action.meta.arg })
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.loading = false
        state.messages.push({
          role: 'assistant',
          kind: action.payload.form_data ? 'success' : 'normal',
          text: action.payload.reply,
        })
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.loading = false
        state.messages.push({
          role: 'assistant',
          kind: 'error',
          text: `Sorry, something went wrong: ${action.error.message}`,
        })
      })
  },
})

export default chatSlice.reducer
