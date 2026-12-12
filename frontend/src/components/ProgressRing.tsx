export function ProgressRing({ safe, total }: { safe: number; total: number }) {
  const percent = total ? Math.round((100 * safe) / total) : 0
  const circumference = 2 * Math.PI * 70
  return (
    <div
      className="progress-ring"
      role="img"
      aria-label={`${percent}% keluarga tercatat aman, ${safe} dari ${total} KK`}
    >
      <svg viewBox="0 0 164 164" aria-hidden="true">
        <circle
          cx="82"
          cy="82"
          r="70"
          fill="none"
          stroke="#e5e9f4"
          strokeWidth="10"
        />
        <circle
          cx="82"
          cy="82"
          r="70"
          fill="none"
          stroke="#2c47b5"
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={circumference * (1 - percent / 100)}
          transform="rotate(-90 82 82)"
        />
      </svg>
      <div>
        <strong>
          {percent}
          <span>%</span>
        </strong>
        <span>KK tercatat aman</span>
      </div>
    </div>
  )
}
