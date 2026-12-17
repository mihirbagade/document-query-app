const LINES = [150, 168, 132, 160, 144, 168, 96]
const HIGHLIGHTS = [
  { line: 1, x: 62, width: 74 },
  { line: 3, x: 24, width: 98 },
  { line: 5, x: 88, width: 60 },
]

const lineY = (index) => 62 + index * 22

/** A page with a highlighter picking out phrases, one after another. */
export default function PageIllustration() {
  return (
    <svg className="page-illustration" viewBox="0 0 216 240" aria-hidden="true">
      <rect className="page-sheet" x="1" y="1" width="214" height="238" rx="12" />
      <rect className="page-title" x="24" y="28" width="84" height="10" rx="5" />
      {LINES.map((width, index) => (
        <rect
          key={index}
          className="page-line"
          x="24"
          y={lineY(index)}
          width={width}
          height="6"
          rx="3"
        />
      ))}
      {HIGHLIGHTS.map(({ line, x, width }, index) => (
        <rect
          key={line}
          className="page-highlight"
          style={{ animationDelay: `${index * 0.9}s` }}
          x={x}
          y={lineY(line) - 5}
          width={width}
          height="16"
          rx="4"
        />
      ))}
    </svg>
  )
}
