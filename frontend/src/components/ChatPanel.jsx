import { useEffect, useRef, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { sendChatMessage } from '../store/chatSlice'

export default function ChatPanel() {
  const dispatch = useDispatch()
  const { messages, loading } = useSelector((state) => state.chat)
  const [input, setInput] = useState('')
  const scrollRef = useRef(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, loading])

  const send = () => {
    const message = input.trim()
    if (!message || loading) return
    setInput('')
    dispatch(sendChatMessage(message))
  }

  return (
    <aside className="card chat-card">
      <div className="chat-header">
        <h3>🤖 AI Assistant</h3>
        <p className="muted">Log Interaction details here via chat</p>
      </div>

      <div className="chat-messages" ref={scrollRef}>
        {messages.map((msg, i) => (
          <div key={i} className={`bubble ${msg.role} ${msg.kind || ''}`}>
            {msg.kind === 'success' && '✅ '}
            {msg.text}
          </div>
        ))}
        {loading && <div className="bubble assistant typing">Thinking…</div>}
      </div>

      <div className="chat-input-row">
        <textarea
          rows={2}
          placeholder="Describe Interaction..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              send()
            }
          }}
        />
        <button type="button" className="btn-primary log-btn" disabled={loading} onClick={send}>
          ⚠ Log
        </button>
      </div>
    </aside>
  )
}
