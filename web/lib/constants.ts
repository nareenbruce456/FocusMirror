// Matches src/config.py's FRAME_WIDTH/FRAME_HEIGHT on the Python backend.
// Keeping the displayed video at this exact size means bounding boxes
// returned by the backend map 1:1 onto the page with no extra scaling math.
export const FRAME_WIDTH = 960;
export const FRAME_HEIGHT = 540;

export const WS_URL = "ws://localhost:8000/ws/session";

export const STATE_COLORS: Record<string, string> = {
  FOCUSED: "#16a34a", // green
  DISTRACTED: "#ea580c", // orange
  SLEEPY: "#dc2626", // red
  AWAY: "#6b7280", // gray
};

export const BREAK_PRESET_MINUTES = [5, 10, 15];
export const DEFAULT_BREAK_MINUTES = 5;
