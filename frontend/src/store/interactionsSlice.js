import { createAsyncThunk, createSlice } from '@reduxjs/toolkit'
import { api } from '../api'

export const fetchInteractions = createAsyncThunk('interactions/fetch', () =>
  api.getInteractions()
)

export const fetchHcps = createAsyncThunk('interactions/fetchHcps', () => api.getHcps())

const interactionsSlice = createSlice({
  name: 'interactions',
  initialState: { list: [], hcps: [] },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.list = action.payload
      })
      .addCase(fetchHcps.fulfilled, (state, action) => {
        state.hcps = action.payload
      })
  },
})

export default interactionsSlice.reducer
