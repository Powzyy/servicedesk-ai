
import { useEffect, useState } from 'react'
import {
  Ticket, Sparkles, Check, RefreshCw,
  LoaderCircle
} from 'lucide-react'

type Draft = {
  title: string
  description: string
  category: string
  priority: string
  assigned_team: string
}

type SavedTicket = Draft & {
  id: number
  ticket_number: string
  status: string
}

type Props = {
  initialReport: string
  conversationId: string | null
}

async function api<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const response = await fetch(path, options)

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`)
  }

  return response.json()
}

export default function TicketPanel({
  initialReport,
  conversationId
}: Props) {

  const [report, setReport] = useState(initialReport)
  const [draft, setDraft] = useState<Draft | null>(null)
  const [tickets, setTickets] = useState<SavedTicket[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [listError, setListError] = useState('')

  useEffect(() => {
    const controller = new AbortController()

    api<SavedTicket[]>('/api/tickets', {
      signal: controller.signal
    })
      .then(setTickets)
      .catch(() => {
        if (!controller.signal.aborted) {
          setListError('Unable to load tickets.')
        }
      })

    return () => controller.abort()
  }, [])

  async function refreshTickets() {
    setListError('')

    try {
      setTickets(await api<SavedTicket[]>('/api/tickets'))
    } catch {
      setListError('Unable to load tickets.')
    }
  }

  async function generateDraft() {
    if (report.trim().length < 5 || busy) return

    setBusy(true)
    setError('')
    setSuccess('')
    setDraft(null)

    try {
      const result = await api<Draft>('/api/tickets/draft', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          message: report.trim()
        })
      })

      setDraft(result)

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Ticket generation failed.'
      )
    } finally {
      setBusy(false)
    }
  }

  async function confirmTicket() {
    if (!draft || busy) return

    setBusy(true)
    setError('')

    try {
      const ticket = await api<SavedTicket>('/api/tickets', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          title: draft.title.trim(),
          description: draft.description.trim(),
          category: draft.category,
          conversation_id: conversationId,
          confirmed: true
        })
      })

      setSuccess(`${ticket.ticket_number} created successfully.`)
      setDraft(null)
      setReport('')

      await refreshTickets()

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Ticket creation failed.'
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <header className="header">
        <div>
          <h3>Ticket Management</h3>
          <small>AI-assisted IT support requests</small>
        </div>

        <Ticket size={24} />
      </header>

      <div className="chat">
        <div className="ticket-workspace">

          <div className="ticket-stats">
            {['Open', 'In Progress', 'Resolved'].map(status => (
              <div className="ticket-stat" key={status}>
                <small>{status}</small>
                <h2>
                  {tickets.filter(t => t.status === status).length}
                </h2>
              </div>
            ))}
          </div>

          <section className="ticket-section">
            <h2>Create a support ticket</h2>

            <p className="muted">
              Describe your issue and let AI prepare a ticket.
              Review the information before confirming.
              Never include passwords or credentials.
            </p>

            <textarea
              className="ticket-input"
              aria-label="Employee issue"
              placeholder="Describe the employee's issue..."
              value={report}
              maxLength={4000}
              disabled={busy}
              onChange={event => {
                setReport(event.target.value)
                setDraft(null)
              }}
            />

            <button
              className="action-button"
              onClick={generateDraft}
              disabled={busy || report.trim().length < 5}
            >
              {busy
                ? <LoaderCircle className="spinner" size={18} />
                : <Sparkles size={18} />}

              Generate AI ticket
            </button>

            {error && (
              <div className="error" role="alert">
                {error}
              </div>
            )}

            {success && (
              <div className="ticket-success" role="status">
                <Check size={18} />
                {success}
              </div>
            )}
          </section>

          {draft && (
            <section className="ticket-section">
              <h2>Review proposed ticket</h2>

              <p className="muted">
                Nothing will be saved until you confirm.
              </p>

              <label className="ticket-label">
                Title
                <input
                  value={draft.title}
                  maxLength={150}
                  disabled={busy}
                  onChange={event => setDraft({
                    ...draft,
                    title: event.target.value
                  })}
                />
              </label>

              <label className="ticket-label">
                Description
                <textarea
                  className="ticket-input"
                  value={draft.description}
                  maxLength={2000}
                  disabled={busy}
                  onChange={event => setDraft({
                    ...draft,
                    description: event.target.value
                  })}
                />
              </label>

              <div className="ticket-details">
                <div>
                  <small>Category</small>
                  <strong>{draft.category}</strong>
                </div>

                <div>
                  <small>Priority</small>
                  <strong>{draft.priority}</strong>
                </div>

                <div>
                  <small>Assigned team</small>
                  <strong>{draft.assigned_team}</strong>
                </div>
              </div>

              <div className="ticket-actions">
                <button
                  className="action-button"
                  onClick={confirmTicket}
                  disabled={
                    busy ||
                    draft.title.trim().length < 5 ||
                    draft.description.trim().length < 10
                  }
                >
                  <Check size={18} />
                  Confirm and create
                </button>

                <button
                  className="secondary-button"
                  disabled={busy}
                  onClick={() => setDraft(null)}
                >
                  Cancel
                </button>
              </div>
            </section>
          )}

          <section className="ticket-section">
            <div className="ticket-heading">
              <h2>Support tickets</h2>

              <button
                className="secondary-button"
                onClick={refreshTickets}
                disabled={busy}
              >
                <RefreshCw size={16} />
                Refresh
              </button>
            </div>

            {listError && (
              <p className="error">{listError}</p>
            )}

            {tickets.length === 0 ? (
              <p className="muted">No tickets loaded.</p>
            ) : (
              <div className="ticket-table-wrap">
                <table className="ticket-table">
                  <thead>
                    <tr>
                      <th>Ticket</th>
                      <th>Title</th>
                      <th>Priority</th>
                      <th>Assigned team</th>
                      <th>Status</th>
                    </tr>
                  </thead>

                  <tbody>
                    {tickets.map(ticket => (
                      <tr key={ticket.id}>
                        <td className="ticket-number">
                          {ticket.ticket_number}
                        </td>

                        <td>{ticket.title}</td>

                        <td>
                          <span className={
                            `priority ${ticket.priority.toLowerCase()}`
                          }>
                            {ticket.priority}
                          </span>
                        </td>

                        <td>{ticket.assigned_team}</td>
                        <td>{ticket.status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>

        </div>
      </div>
    </>
  )
}
