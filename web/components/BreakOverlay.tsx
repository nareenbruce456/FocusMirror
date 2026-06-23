"use client";

interface BreakOverlayProps {
  remainingSeconds: number;
  totalSeconds: number;
  onEndBreak: () => void;
}

function formatTime(seconds: number) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export default function BreakOverlay({ remainingSeconds, totalSeconds, onEndBreak }: BreakOverlayProps) {
  const progress = totalSeconds > 0 ? 1 - remainingSeconds / totalSeconds : 0;

  return (
    <div className="absolute inset-0 flex flex-col items-center justify-center gap-4 bg-zinc-900 text-white">
      <svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" className="opacity-70">
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7v5l3 3" />
      </svg>
      <div className="text-5xl font-semibold tracking-tight tabular-nums">{formatTime(remainingSeconds)}</div>
      <div className="text-sm text-zinc-400">On a break -- tracking is paused</div>
      <button
        onClick={onEndBreak}
        className="mt-1 rounded-full bg-white px-5 py-2 text-sm font-medium text-zinc-900 transition hover:bg-zinc-200"
      >
        End break now
      </button>
      <div className="absolute bottom-0 left-0 h-1 bg-emerald-500 transition-[width]" style={{ width: `${progress * 100}%` }} />
    </div>
  );
}
