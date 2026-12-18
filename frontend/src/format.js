const UNITS = [
  ['day', 86400],
  ['hour', 3600],
  ['minute', 60],
]

const relative = new Intl.RelativeTimeFormat('en', { numeric: 'auto' })

export function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

/** "5 minutes ago", "yesterday", or a date once it is more than a week old. */
export function formatAge(isoDate) {
  const date = new Date(isoDate)
  const seconds = (Date.now() - date) / 1000
  if (seconds > 7 * 86400) {
    return date.toLocaleDateString('en', { day: 'numeric', month: 'short', year: 'numeric' })
  }
  for (const [unit, size] of UNITS) {
    if (seconds >= size) return relative.format(-Math.floor(seconds / size), unit)
  }
  return 'just now'
}

/** A due date as "14 Jan", and whether it has passed or is close. Dates carry no time zone. */
export function formatDue(isoDate) {
  const due = new Date(`${isoDate}T00:00:00`)
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const days = Math.round((due - today) / 86_400_000)
  return {
    label: due.toLocaleDateString('en', { day: 'numeric', month: 'short' }),
    overdue: days < 0,
    soon: days >= 0 && days <= 3,
  }
}
