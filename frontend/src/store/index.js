import { configureStore } from '@reduxjs/toolkit'
import chatReducer from './chatSlice'
import formReducer from './formSlice'
import interactionsReducer from './interactionsSlice'

export const store = configureStore({
  reducer: {
    form: formReducer,
    chat: chatReducer,
    interactions: interactionsReducer,
  },
})
