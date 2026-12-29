export function SkeletonPanel({ rows = 4 }: { rows?: number }) {
  return (
    <div className="glass-card" aria-busy="true" aria-label="Loading content">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <div className="skeleton" style={{ height: 20, width: "36%" }} />
        <div className="skeleton" style={{ height: 20, width: 72, borderRadius: 999 }} />
      </div>
      <div style={{ display: "grid", gap: 10 }}>
        {Array.from({ length: rows }).map((_, idx) => (
          <div
            key={idx}
            className="skeleton"
            style={{ height: 14, width: `${Math.max(40, 94 - idx * 9)}%` }}
          />
        ))}
      </div>
    </div>
  );
}
