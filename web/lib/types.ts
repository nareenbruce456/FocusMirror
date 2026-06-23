export type FocusState = "FOCUSED" | "DISTRACTED" | "SLEEPY" | "AWAY";

export interface PhoneInfo {
  present: boolean;
  held: boolean;
  confidence: number;
  bbox: [number, number, number, number] | null;
}

export interface SessionStats {
  total_seconds: number;
  seconds_per_state: Record<FocusState, number>;
  phone_pickups: number;
  longest_focus_streak_seconds: number;
  total_break_seconds: number;
  break_count: number;
}

export interface FrameResult {
  type: "result";
  state: FocusState;
  ear: number;
  mar: number;
  phone: PhoneInfo;
  session: SessionStats;
  frame_width: number;
  frame_height: number;
}

export interface SessionSummary {
  type: "summary";
  session: SessionStats;
  csv_path: string;
}

export type ServerMessage = FrameResult | SessionSummary;
