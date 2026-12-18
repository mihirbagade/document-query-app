const initials = (name) =>
  name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')

export default function Account({ user, onSignOut, onOpenProfile }) {
  return (
    <div className="account">
      <span className="account-avatar" aria-hidden="true">
        {initials(user.name) || '?'}
      </span>
      <span className="account-text">
        <span className="account-name">{user.name}</span>
        <span className="account-email">{user.email}</span>
      </span>
      <button
        type="button"
        className="icon-button"
        aria-label="Edit profile"
        title="Your profile"
        onClick={onOpenProfile}
      >
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <circle cx="10" cy="7" r="3.2" />
          <path d="M3.8 16.5c.7-3 3.1-4.5 6.2-4.5s5.5 1.5 6.2 4.5" />
        </svg>
      </button>
      <button
        type="button"
        className="icon-button"
        aria-label="Sign out"
        title="Sign out"
        onClick={onSignOut}
      >
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M8 3.5H5a1.5 1.5 0 0 0-1.5 1.5v10A1.5 1.5 0 0 0 5 16.5h3M12.5 13.5 16 10l-3.5-3.5M16 10H8" />
        </svg>
      </button>
    </div>
  )
}
