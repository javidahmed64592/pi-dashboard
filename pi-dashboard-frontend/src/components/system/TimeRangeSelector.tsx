type TimeRange = 3600 | 14400 | 43200 | 86400 | 259200 | 604800;

interface TimeRangeSelectorProps {
  selectedRange: TimeRange;
  onRangeChange: (range: TimeRange) => void;
}

// Metrics are kept for 7 days, unless `metrics_lifetime_days` is changed in config.json
const TIME_RANGES: { label: string; seconds: TimeRange }[] = [
  { label: "1h", seconds: 3600 },
  { label: "4h", seconds: 14400 },
  { label: "12h", seconds: 43200 },
  { label: "24h", seconds: 86400 },
  { label: "3d", seconds: 259200 },
  { label: "7d", seconds: 604800 },
];

export default function TimeRangeSelector({
  selectedRange,
  onRangeChange,
}: TimeRangeSelectorProps) {
  return (
    <div className="flex flex-wrap gap-2" role="group" aria-label="Time range">
      {TIME_RANGES.map(range => (
        <button
          key={range.seconds}
          aria-pressed={selectedRange === range.seconds}
          onClick={() => onRangeChange(range.seconds)}
          className={`px-3 py-2 rounded border transition-all font-mono text-sm ${
            selectedRange === range.seconds
              ? "bg-neon-green text-background border-neon-green shadow-neon"
              : "bg-background-secondary text-text-primary border-border hover:border-neon-green"
          }`}
        >
          {range.label}
        </button>
      ))}
    </div>
  );
}

export type { TimeRange };
