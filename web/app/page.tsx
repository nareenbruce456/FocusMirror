"use client";

import { useFocusSession } from "@/hooks/useFocusSession";
import { useElementSize } from "@/hooks/useElementSize";
import FocusOverlay from "@/components/FocusOverlay";
import BreakOverlay from "@/components/BreakOverlay";
import BreakPicker from "@/components/BreakPicker";
import SessionSummaryView from "@/components/SessionSummaryView";
import { FRAME_WIDTH, FRAME_HEIGHT, STATE_COLORS } from "@/lib/constants";
import { FocusState } from "@/lib/types";

const STATE_LEGEND: { label: string; state: FocusState; description: string }[] = [
  { label: "Focused", state: "FOCUSED", description: "Eyes open, no phone in hand" },
  { label: "Distracted", state: "DISTRACTED", description: "Phone detected" },
  { label: "Sleepy", state: "SLEEPY", description: "Eyes closed or yawning" },
  { label: "Away", state: "AWAY", description: "No face in frame" },
];

export default function Home() {
  const {
    videoRef,
    canvasRef,
    status,
    result,
    summary,
    fps,
    errorMessage,
    breakState,
    start,
    stop,
    reset,
    startBreak,
    endBreak,
  } = useFocusSession();
  const { ref: stageRef, size: stageSize } = useElementSize<HTMLDivElement>();

  const isIdle = status === "idle" || status === "error";

  // The video stage is rendered at its true FRAME_WIDTH x FRAME_HEIGHT (so
  // FocusOverlay's pixel-based bbox positions stay exact), then visually
  // scaled down with a CSS transform to fit whatever space is left in the
  // viewport. This keeps the whole page fitting on one screen without
  // ever touching the overlay's coordinate math.
  const scale =
    stageSize.width > 0 && stageSize.height > 0
      ? Math.min(stageSize.width / FRAME_WIDTH, stageSize.height / FRAME_HEIGHT, 1)
      : 1;
  const scaledWidth = scale * FRAME_WIDTH;
  const scaledHeight = scale * FRAME_HEIGHT;

  return (
    <div className="relative flex h-dvh w-full flex-col items-center overflow-hidden bg-gradient-to-b from-zinc-50 to-zinc-100 px-4 py-4 dark:from-zinc-950 dark:to-zinc-900">
      <div className="pointer-events-none absolute -top-40 left-1/2 h-80 w-[40rem] -translate-x-1/2 rounded-full bg-emerald-200/40 blur-3xl dark:bg-emerald-500/10" />

      <header className="relative z-10 mb-2 flex shrink-0 flex-col items-center gap-1 text-center">
        <div className="flex items-center gap-2">
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-zinc-900 text-white dark:bg-white dark:text-zinc-900">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7z" />
              <circle cx="12" cy="12" r="3" />
            </svg>
          </span>
          <h1 className="text-lg font-semibold tracking-tight text-zinc-900 dark:text-zinc-50">
            FocusMirror
          </h1>
        </div>
        <p className="max-w-sm text-xs text-zinc-500 dark:text-zinc-400">
          Real-time focus tracking from your webcam. Nothing leaves your machine.
        </p>
      </header>

      {status === "ended" && summary ? (
        <div className="flex min-h-0 flex-1 items-center">
          <SessionSummaryView summary={summary} onRestart={reset} />
        </div>
      ) : (
        <div className="relative z-10 flex min-h-0 w-full flex-1 flex-col items-center gap-2">
          <div ref={stageRef} className="relative flex min-h-0 w-full flex-1 items-center justify-center">
            <div className="relative" style={{ width: scaledWidth || FRAME_WIDTH, height: scaledHeight || FRAME_HEIGHT }}>
              <div
                className="absolute top-0 left-0 overflow-hidden rounded-3xl bg-black shadow-xl ring-1 ring-black/5"
                style={{
                  width: FRAME_WIDTH,
                  height: FRAME_HEIGHT,
                  transform: `scale(${scale})`,
                  transformOrigin: "top left",
                }}
              >
                <video ref={videoRef} muted playsInline className="h-full w-full scale-x-[-1] object-cover" />
                <canvas ref={canvasRef} width={FRAME_WIDTH} height={FRAME_HEIGHT} className="hidden" />

                {isIdle && (
                  <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 text-zinc-500">
                    <svg
                      width="40"
                      height="40"
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.5"
                      className="opacity-60"
                    >
                      <path d="M23 7l-7 5 7 5V7z" />
                      <rect x="1" y="5" width="15" height="14" rx="2" />
                    </svg>
                    <span className="text-sm">Your camera preview will appear here</span>
                  </div>
                )}

                {status === "connecting" && (
                  <div className="absolute inset-0 flex items-center justify-center bg-black/40 text-sm text-white">
                    Connecting to camera and backend...
                  </div>
                )}

                {status === "live" && (
                  <div className="absolute top-3 right-3 flex items-center gap-1.5 rounded-full bg-black/50 px-2.5 py-1 text-xs font-medium text-white">
                    <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-red-500" />
                    LIVE
                  </div>
                )}

                <FocusOverlay result={result} fps={fps} />

                {breakState && (
                  <BreakOverlay
                    remainingSeconds={breakState.remainingSeconds}
                    totalSeconds={breakState.totalSeconds}
                    onEndBreak={endBreak}
                  />
                )}
              </div>
            </div>
          </div>

          {errorMessage && (
            <p className="shrink-0 max-w-md rounded-lg bg-red-50 px-4 py-2 text-center text-sm text-red-600 dark:bg-red-950/40 dark:text-red-400">
              {errorMessage}
            </p>
          )}

          <div className="shrink-0 flex gap-3">
            {isIdle ? (
              <button
                onClick={start}
                className="flex items-center gap-2 rounded-full bg-zinc-900 px-6 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-zinc-700 hover:shadow-md dark:bg-white dark:text-zinc-900 dark:hover:bg-zinc-200"
              >
                <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M8 5v14l11-7z" />
                </svg>
                Start session
              </button>
            ) : (
              <>
                {status === "live" && !breakState && <BreakPicker onStart={startBreak} />}
                <button
                  onClick={stop}
                  disabled={status === "connecting"}
                  className="flex items-center gap-2 rounded-full bg-red-600 px-6 py-2.5 text-sm font-medium text-white shadow-sm transition hover:bg-red-500 disabled:opacity-50"
                >
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="currentColor">
                    <rect x="6" y="6" width="12" height="12" />
                  </svg>
                  Stop session
                </button>
              </>
            )}
          </div>

          {isIdle && (
            <div className="shrink-0 flex flex-wrap justify-center gap-2">
              {STATE_LEGEND.map((item) => (
                <div
                  key={item.state}
                  title={item.description}
                  className="flex items-center gap-2 rounded-full border border-zinc-200 bg-white/70 px-3 py-1 text-xs text-zinc-600 backdrop-blur-sm dark:border-zinc-800 dark:bg-zinc-900/60 dark:text-zinc-300"
                >
                  <span className="h-2 w-2 rounded-full" style={{ backgroundColor: STATE_COLORS[item.state] }} />
                  {item.label}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
