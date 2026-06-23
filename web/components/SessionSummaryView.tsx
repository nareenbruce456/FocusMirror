"use client";

import { SessionSummary } from "@/lib/types";
import { STATE_COLORS } from "@/lib/constants";

interface SessionSummaryViewProps {
  summary: SessionSummary;
  onRestart: () => void;
}

export default function SessionSummaryView({ summary, onRestart }: SessionSummaryViewProps) {
  const { session } = summary;

  return (
    <div className="flex flex-col gap-6 w-full max-w-md rounded-2xl border border-zinc-200 bg-white p-8 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
      <h2 className="text-2xl font-semibold text-zinc-900 dark:text-zinc-50">Session summary</h2>

      <div className="flex flex-col gap-2">
        {Object.entries(session.seconds_per_state).map(([state, seconds]) => (
          <div key={state} className="flex items-center justify-between text-sm">
            <span className="flex items-center gap-2 text-zinc-700 dark:text-zinc-300">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: STATE_COLORS[state] ?? "#6b7280" }}
              />
              {state}
            </span>
            <span className="font-mono text-zinc-900 dark:text-zinc-50">{Math.round(seconds)}s</span>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-4 border-t border-zinc-200 pt-4 text-sm dark:border-zinc-800">
        <div>
          <div className="text-zinc-500 dark:text-zinc-400">Total time</div>
          <div className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">
            {Math.round(session.total_seconds)}s
          </div>
        </div>
        <div>
          <div className="text-zinc-500 dark:text-zinc-400">Break time</div>
          <div className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">
            {Math.round(session.total_break_seconds)}s
          </div>
        </div>
        <div>
          <div className="text-zinc-500 dark:text-zinc-400">Phone pickups</div>
          <div className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">{session.phone_pickups}</div>
        </div>
        <div>
          <div className="text-zinc-500 dark:text-zinc-400">Breaks taken</div>
          <div className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">{session.break_count}</div>
        </div>
        <div>
          <div className="text-zinc-500 dark:text-zinc-400">Best focus streak</div>
          <div className="text-lg font-semibold text-zinc-900 dark:text-zinc-50">
            {Math.round(session.longest_focus_streak_seconds)}s
          </div>
        </div>
        <div className="col-span-2">
          <div className="text-zinc-500 dark:text-zinc-400">Timeline saved</div>
          <div className="text-xs text-zinc-600 dark:text-zinc-400 break-all">{summary.csv_path}</div>
        </div>
      </div>

      <button
        onClick={onRestart}
        className="mt-2 rounded-full bg-zinc-900 px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-zinc-700 dark:bg-zinc-50 dark:text-zinc-900 dark:hover:bg-zinc-300"
      >
        Start new session
      </button>
    </div>
  );
}
