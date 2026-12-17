/** Helpers for the { text, match } pieces the API returns. */
export const toText = (segments) => segments.map((segment) => segment.text).join('')

/** Splits segments at line breaks, so each sentence can be shown on its own. */
export function toLines(segments) {
  const lines = [[]]
  for (const { text, match } of segments) {
    text.split('\n').forEach((part, index) => {
      if (index > 0) lines.push([])
      if (part) lines.at(-1).push({ text: part, match })
    })
  }
  return lines
}
