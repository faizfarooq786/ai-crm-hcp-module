import { useEffect } from 'react'
import { useDispatch } from 'react-redux'
import ChatPanel from './components/ChatPanel'
import InteractionForm from './components/InteractionForm'
import InteractionList from './components/InteractionList'
import { fetchHcps, fetchInteractions } from './store/interactionsSlice'

export default function App() {
  const dispatch = useDispatch()

  useEffect(() => {
    dispatch(fetchHcps())
    dispatch(fetchInteractions())
  }, [dispatch])

  return (
    <div className="page">
      <header className="page-header">
        <h1>Log HCP Interaction</h1>
        <p className="muted">AI-First CRM · Healthcare Professional Module</p>
      </header>
      <main className="layout">
        <div className="left-col">
          <InteractionForm />
          <InteractionList />
        </div>
        <ChatPanel />
      </main>
    </div>
  )
}
