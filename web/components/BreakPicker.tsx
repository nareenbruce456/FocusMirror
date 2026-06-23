"use client";

import { useState } from "react";
import { BREAK_PRESET_MINUTES, DEFAULT_BREAK_MINUTES } from "@/lib/constants";

interface BreakPickerProps {
  onStart: (seconds: number) => void;
}

export default function BreakPicker({ onStart }: BreakPickerProps) {
  const [open, setOpen] = useState(false);
  const [minutes, setMinutes] = useState(DEFAULT_BREAK_MINUTES);

  if (!open) {
    return (
      <button
        onClick={() => setOpen(true)}
        className="flex items-center gap-2 rounded-full border border-zinc-300 bg-white px-5 py-2.5 text-sm font-medium text-zinc-700 shadow-sm transition hover:bg-zinc-50 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-200 dark:hover:bg-zinc-800"
      >
        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 7v5l3 3" />
        </svg>
        Take a break
      </button>
    );
  }

  return (
    <div className="flex flex-col items-center gap-2 rounded-2xl border border-zinc-200 bg-white p-3 shadow-sm dark:border-zinc-800 dark:bg-zinc-900">
      <div className="flex items-center gap-1.5">
        {BREAK_PRESET_MINUTES.map((m) => (
          <button
            key={m}
            onClick={() => setMinutes(m)}
            className={`rounded-full px-3 py-1 text-xs font-medium transition ${
              minutes === m
                ? "bg-zinc-900 text-white dark:bg-white dark:text-zinc-900"
                : "bg-zinc-100 text-zinc-600 hover:bg-zinc-200 dark:bg-zinc-800 dark:text-zinc-300 dark:hover:bg-zinc-700"
            }`}
          >
            {m}m
          </button>
        ))}
        <input
          type="number"
          min={1}
          max={120}
          value={minutes}
          onChange={(e) => setMinutes(Math.max(1, Math.min(120, Number(e.target.value) || 1)))}
          className="w-14 rounded-full border border-zinc-200 px-2 py-1 text-center text-xs dark:border-zinc-700 dark:bg-zinc-800 dark:text-zinc-100"
        />
        <span className="text-xs text-zinc-500 dark:text-zinc-400">min</span>
      </div>
      <div className="flex gap-2">
        <button
          onClick={() => setOpen(false)}
          className="rounded-full px-4 py-1.5 text-xs font-medium text-zinc-500 transition hover:bg-zinc-100 dark:text-zinc-400 dark:hover:bg-zinc-800"
        >
          Cancel
        </button>
        <button
          onClick={() => {
            onStart(minutes * 60);
            setOpen(false);
          }}
          className="rounded-full bg-zinc-900 px-4 py-1.5 text-xs font-medium text-white transition hover:bg-zinc-700 dark:bg-white dark:text-zinc-900 dark:hover:bg-zinc-200"
        >
          Start break
        </button>
      </div>
    </div>
  );
}
