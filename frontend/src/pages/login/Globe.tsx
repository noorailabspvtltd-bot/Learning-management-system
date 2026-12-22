/** A decorative glossy globe. Size and position come from the class name. */
export default function Globe({ className }: { className: string }) {
  return (
    <div className={`signin-globe ${className}`} aria-hidden="true">
      <svg viewBox="0 0 100 100" fill="none" stroke="currentColor" strokeWidth="0.6">
        <g transform="rotate(-18 50 50)">
          <ellipse cx="50" cy="50" rx="18" ry="49.5" />
          <ellipse cx="50" cy="50" rx="38" ry="49.5" />
          <ellipse cx="50" cy="50" rx="49.5" ry="14" />
          <path d="M8 24 Q50 40 92 24 M8 76 Q50 92 92 76" />
        </g>
      </svg>
    </div>
  );
}
