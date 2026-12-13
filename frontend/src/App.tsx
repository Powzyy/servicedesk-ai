import TicketPanel from './TicketPanel'
import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import {
  Bot, Headset, Send, Plus, Wifi, Shield,
  Folder, KeyRound, MessageSquare, Ticket,
  BookOpen, Workflow, ChartNoAxesColumn,
  LoaderCircle, UserRound
} from 'lucide-react'

type Source = {
  id: string
  title: string
  score: number | null
  match_type?: string
}

type Message = {
  role: 'user' | 'assistant'
  content: string
sources?: Source[]
}

const topics = [
  {
    icon: Wifi,
    title: 'Network connectivity',
    prompt: 'I cannot connect to the company network.'
  },
  {
    icon: Shield,
    title: 'VPN issues',
    prompt: 'My VPN connection is not working.'
  },
  {
    icon: Folder,
    title: 'Shared drives',
    prompt: 'I cannot access my shared network drive.'
  },
  {
    icon: KeyRound,
    title: 'Account access',
    prompt: 'I cannot sign into my work account.'
  }
]

function App() {
  const [messages, setMessages] = useState<Message[]>([])
  const [conversationId, setConversationId] = useState<string | null>(null)
  const [view, setView] = useState<'assistant' | 'tickets'>('assistant')
  const [ticketReport, setTicketReport] = useState('')
  const [ticketConversationId, setTicketConversationId] = useState<string | null>(null)  
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading, error])

  async function sendMessage(message: string) {
    const text = message.trim()

    if (!text || loading) return

    setMessages(previous => [
      ...previous,
      { role: 'user', content: text }
    ])

    setInput('')
    setLoading(true)
    setError('')

    try {
      const response = await fetch('/api/chat', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: text,
          conversation_id: conversationId
         })
      })

      if (!response.ok) {
        throw new Error(`Request failed: ${response.status}`)
      }

      const data = await response.json()
           if (typeof data.conversation_id === 'string') {
        setConversationId(data.conversation_id)

      if (data.action?.type === 'draft_ticket') {
        openTickets(true, data.conversation_id)
      }
      }

      if (typeof data.answer !== 'string') {
        throw new Error('Invalid API response')
      }

      setMessages(previous => [
        ...previous,
        {
          role: 'assistant',
          content: data.answer,
          sources: Array.isArray(data.sources)
            ? data.sources
            : []
        }
      ])
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Unable to reach the AI assistant.'
      )
    } finally {
      setLoading(false)
    }
  }

function openTickets(
    fromChat = false,
    activeConversationId = conversationId
  ) {
  const report = fromChat
    ? messages
        .filter(message => message.role === 'user')
        .map(message => message.content)
        .join('\n')
        .slice(-4000)
    : ''

  setTicketReport(report)

  setTicketConversationId(
    fromChat ? activeConversationId : null
  )

  setView('tickets')
	}
  function newChat() {
    setMessages([])
    setInput('')
    setError('')
    setConversationId(null)
    setView('assistant')
  }

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">
            <Headset size={25} />
          </div>
          <div>
            <h2>ServiceDesk AI</h2>
            <small>Enterprise IT Support</small>
          </div>
        </div>

        <button
          className="new-chat"
          onClick={newChat}
          disabled={loading}
        >
          <Plus size={18} /> New conversation
        </button>

        <div className="nav-label">WORKSPACE</div>

	        <nav>
	  <button
	    className={`nav-item nav-button ${
	      view === 'assistant' ? 'active' : ''
	    }`}
	    onClick={() => setView('assistant')}
	    disabled={loading}
	  >
	    <MessageSquare size={18} />
	    AI Assistant
	  </button>

	  <button
	    className={`nav-item nav-button ${
	      view === 'tickets' ? 'active' : ''
	    }`}
	    onClick={() => openTickets()}
	    disabled={loading || view === 'tickets'}
	  >
	    <Ticket size={18} />
	    Tickets
	  </button>

	  {[
	    { icon: BookOpen, title: 'Knowledge Base' },
	    { icon: Workflow, title: 'Automation' },
	    { icon: ChartNoAxesColumn, title: 'Analytics' }
	  ].map(item => (
	    <div className="nav-item upcoming" key={item.title}>
	      <item.icon size={18} />
	      {item.title}
	      <span>SOON</span>
	    </div>
	  ))}
	</nav>

        <div className="system-info">
          <div className="nav-label">AI ENGINE</div>
          <strong>Qwen3 8B</strong>
          <small>Local inference</small>
          <small>NVIDIA RTX 3060 · 12 GB</small>
          <div className="version">Version 0.1.0</div>
        </div>
      </aside>

      <main className="main">
        {view === 'tickets' ? (
	  <TicketPanel
	    initialReport={ticketReport}
	    conversationId={ticketConversationId}
	  />
	) : (
	  <>
        <header className="header">
          <div>
            <h3>AI Support Assistant</h3>
            <small>Intelligent IT troubleshooting</small>
          </div>
          <div className="ticket-actions">
	  <button
	    className="secondary-button"
	    disabled={loading || messages.length === 0}
	    onClick={() => openTickets(true)}
	  >
	    <Ticket size={17} />
	    Create ticket
	  </button>
	</div>
        </header>

        <div className="chat">
          {messages.length === 0 && (
            <div className="welcome">
              <div className="bot-logo">
                <Bot size={40} />
              </div>

              <h1>How can I help you?</h1>

              <p>
                Describe your IT issue to receive
                troubleshooting assistance.
              </p>

              <div className="topics">
                {topics.map(topic => (
                  <button
                    className="topic"
                    key={topic.title}
                    onClick={() => sendMessage(topic.prompt)}
                    disabled={loading}
                  >
                    <topic.icon size={24} />
                    <strong>{topic.title}</strong>
                    <small>{topic.prompt}</small>
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="messages">
            {messages.map((message, index) => (
              <div
                className={`message ${message.role}`}
                key={index}
              >
                <div className="avatar">
                  {message.role === 'assistant'
                    ? <Bot size={20} />
                    : <UserRound size={20} />}
                </div>

                <div className="message-body">
                  <strong>
                    {message.role === 'assistant'
                      ? 'ServiceDesk AI'
                      : 'You'}
                  </strong>

                  {message.role === 'assistant' ? (
                    
<>
  <ReactMarkdown
    components={{
      a: ({ children }) => <span>{children}</span>,
      img: () => null
    }}
  >
    {message.content}
  </ReactMarkdown>

  {message.sources && message.sources.length > 0 && (
    <div className="sources">
      <div className="sources-heading">
        RETRIEVED KNOWLEDGE
      </div>

      {message.sources.map(source => (
        <div className="source-card" key={source.id}>
          <BookOpen size={20} />

          <div>
            <strong>{source.title}</strong>

            <small>Internal knowledge base</small>

            <small>
              Cosine similarity:
		  {source.score == null
		    ? 'Mandatory policy match'
		    : `Cosine similarity: ${source.score.toFixed(4)}`}
            </small>
          </div>
        </div>
      ))}
    </div>
  )}
</>

                  ) : (
                    <p>{message.content}</p>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="loading" role="status">
                <LoaderCircle className="spinner" size={20} />
                Analyzing your request...
              </div>
            )}

            {error && (
              <div className="error" role="alert">
                {error}. Please check the backend and try again.
              </div>
            )}

            <div ref={bottomRef} />
          </div>
        </div>

        <footer className="composer-area">
          <form
            className="composer"
            onSubmit={event => {
              event.preventDefault()
              void sendMessage(input)
            }}
          >
            <textarea
              aria-label="Describe your IT issue"
              placeholder="Describe your IT issue..."
              value={input}
              maxLength={4000}
              onChange={event => setInput(event.target.value)}
              onKeyDown={event => {
                if (
                  event.key === 'Enter' &&
                  !event.shiftKey &&
                  !event.nativeEvent.isComposing
                ) {
                  event.preventDefault()
                  void sendMessage(input)
                }
              }}
            />

            <button
              className="send"
              type="submit"
              disabled={loading || !input.trim()}
              aria-label="Send message"
            >
              <Send size={20} />
            </button>
          </form>

          <small className="disclaimer">
            AI responses may contain errors.
            Never share passwords or sensitive information.
          </small>
        </footer>
        </>
        )}
      </main>
    </div>
  )
}

export default App

