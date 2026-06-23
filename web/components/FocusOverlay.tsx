"use client";

import { FrameResult } from "@/lib/types";
import { STATE_COLORS } from "@/lib/constants";

interface FocusOverlayProps {
  result: FrameResult | null;
  fps: number;
}

export default function FocusOverlay({ result, fps }: FocusOverlayProps) {
  if (!result) return null;

  const { state, ear, mar, phone, session } = result;
  const stateColor = STATE_COLORS[state] ?? "#6b7280";

  return (
    <>
      {phone.present && phone.bbox && (
        <div
          className="absolute border-2 rounded-sm"
          style={{
            left: phone.bbox[0],
            top: phone.bbox[1],
            width: phone.bbox[2] - phone.bbox[0],
            height: phone.bbox[3] - phone.bbox[1],
            borderColor: phone.held ? "#ea580c" : "#9ca3af",
          }}
        >
          <span
            className="absolute -top-6 left-0 text-xs font-medium px-1.5 py-0.5 rounded"
            style={{ color: phone.held ? "#ea580c" : "#9ca3af" }}
          >
            phone {phone.confidence.toFixed(2)}
          </span>
        </div>
      )}

      <div
        className="absolute top-3 left-3 px-4 py-2 rounded-lg text-white font-semibold text-lg shadow-md"
        style={{ backgroundColor: stateColor }}
      >
        {state}
      </div>

      <div className="absolute bottom-3 left-3 px-3 py-2 rounded-lg bg-black/60 text-white text-sm font-mono space-y-0.5 backdrop-blur-sm">
        <div>FPS: {fps.toFixed(1)}</div>
        <div>
          EAR: {ear.toFixed(2)} MAR: {mar.toFixed(2)}
        </div>
        <div>Pickups: {session.phone_pickups}</div>
        <div>Best streak: {Math.round(session.longest_focus_streak_seconds)}s</div>
        <div>Session: {Math.round(session.total_seconds)}s</div>
        {session.total_break_seconds > 0 && <div>Break time: {Math.round(session.total_break_seconds)}s</div>}
      </div>
    </>
  );
}
