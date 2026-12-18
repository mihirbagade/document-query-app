import { useState } from 'react'

const STATUS = {
  pending: 'Waiting for your approval',
  approved: 'Saved',
  rejected: 'Dismissed',
}

/** A plan the assistant drafted. It is only saved when the user approves it here. */
export default function ProposalCard({ approval, onDecide, onOpenPlans }) {
  const [busy, setBusy] = useState(null)
  const { payload, status } = approval

  async function decide(decision) {
    setBusy(decision)
    await onDecide(approval.id, decision)
    setBusy(null)
  }

  return (
    <section className={`proposal is-${status}`} aria-label="Proposed plan">
      <header className="proposal-header">
        <span className="proposal-label">Proposed plan</span>
        <span className="proposal-status">{STATUS[status]}</span>
      </header>
      <h3>{payload.title}</h3>

      <ol className="proposal-steps">
        {payload.steps.map((step, index) => (
          <li key={index}>
            <span className="proposal-week">Week {step.target_week}</span>
            <span className="proposal-step">
              <strong>{step.title}</strong>
              {step.details && <small>{step.details}</small>}
            </span>
          </li>
        ))}
      </ol>

      {status === 'pending' && (
        <div className="proposal-actions">
          <button
            type="button"
            className="button"
            disabled={busy !== null}
            onClick={() => decide('approve')}
          >
            {busy === 'approve' ? 'Saving…' : 'Approve and save'}
          </button>
          <button
            type="button"
            className="text-button"
            disabled={busy !== null}
            onClick={() => decide('reject')}
          >
            Dismiss
          </button>
          <span className="proposal-note">Nothing is saved until you approve.</span>
        </div>
      )}
      {status === 'approved' && (
        <p className="proposal-result">
          Saved to your plans.{' '}
          <button type="button" className="text-button" onClick={onOpenPlans}>
            View plans
          </button>
        </p>
      )}
      {status === 'rejected' && <p className="proposal-result">Nothing was saved.</p>}
    </section>
  )
}
