import { useCallback, useEffect, useRef, useState } from "react";
import { FRAME_WIDTH, FRAME_HEIGHT, WS_URL } from "@/lib/constants";
import { FrameResult, ServerMessage, SessionSummary } from "@/lib/types";

export type SessionStatus = "idle" | "connecting" | "live" | "ended" | "error";

export interface BreakState {
  remainingSeconds: number;
  totalSeconds: number;
}

export function useFocusSession() {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const lastFrameTimeRef = useRef<number | null>(null);
  const stoppingRef = useRef(false);
  const onBreakRef = useRef(false);
  const breakIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const [status, setStatus] = useState<SessionStatus>("idle");
  const [result, setResult] = useState<FrameResult | null>(null);
  const [summary, setSummary] = useState<SessionSummary | null>(null);
  const [fps, setFps] = useState(0);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [breakState, setBreakState] = useState<BreakState | null>(null);

  // Held in a ref so the recursive requestAnimationFrame call below always
  // reaches the current closure without making sendNextFrame depend on itself.
  const sendNextFrameRef = useRef<() => void>(() => {});

  const sendNextFrame = useCallback(() => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    const ws = wsRef.current;
    if (
      !video ||
      !canvas ||
      !ws ||
      ws.readyState !== WebSocket.OPEN ||
      stoppingRef.current ||
      onBreakRef.current
    ) {
      return;
    }
    if (video.readyState < 2) {
      requestAnimationFrame(() => sendNextFrameRef.current());
      return;
    }

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Mirror horizontally so the on-screen preview feels natural, and so
    // the frame we send (and the bbox coords we get back) already match
    // what's displayed -- no extra flip math needed when drawing overlays.
    ctx.save();
    ctx.translate(FRAME_WIDTH, 0);
    ctx.scale(-1, 1);
    ctx.drawImage(video, 0, 0, FRAME_WIDTH, FRAME_HEIGHT);
    ctx.restore();

    const dataUrl = canvas.toDataURL("image/jpeg", 0.7);
    ws.send(JSON.stringify({ type: "frame", data: dataUrl }));
  }, []);

  useEffect(() => {
    sendNextFrameRef.current = sendNextFrame;
  }, [sendNextFrame]);

  const start = useCallback(async () => {
    setErrorMessage(null);
    setStatus("connecting");
    stoppingRef.current = false;

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: FRAME_WIDTH, height: FRAME_HEIGHT },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
    } catch {
      setErrorMessage("Could not access the webcam. Check browser permissions.");
      setStatus("error");
      return;
    }

    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      setStatus("live");
      sendNextFrame();
    };

    ws.onmessage = (event) => {
      const message: ServerMessage = JSON.parse(event.data);

      if (message.type === "result") {
        const now = performance.now();
        if (lastFrameTimeRef.current !== null) {
          const instantFps = 1000 / (now - lastFrameTimeRef.current);
          setFps((prev) => (prev === 0 ? instantFps : prev * 0.8 + instantFps * 0.2));
        }
        lastFrameTimeRef.current = now;

        setResult(message);
        sendNextFrame();
      } else if (message.type === "summary") {
        setSummary(message);
        setStatus("ended");
      }
    };

    ws.onerror = () => {
      setErrorMessage("Lost connection to the FocusMirror backend. Is server.py running?");
      setStatus("error");
    };
  }, [sendNextFrame]);

  const clearBreakInterval = useCallback(() => {
    if (breakIntervalRef.current !== null) {
      clearInterval(breakIntervalRef.current);
      breakIntervalRef.current = null;
    }
  }, []);

  const endBreak = useCallback(() => {
    clearBreakInterval();
    if (!onBreakRef.current) return;
    onBreakRef.current = false;
    setBreakState(null);

    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "end_break" }));
    }
    sendNextFrameRef.current(); // resume the frame loop
  }, [clearBreakInterval]);

  const startBreak = useCallback(
    (seconds: number) => {
      const ws = wsRef.current;
      if (!ws || ws.readyState !== WebSocket.OPEN || onBreakRef.current) return;

      onBreakRef.current = true;
      ws.send(JSON.stringify({ type: "start_break" }));
      setBreakState({ remainingSeconds: seconds, totalSeconds: seconds });

      clearBreakInterval();
      breakIntervalRef.current = setInterval(() => {
        setBreakState((prev) => (prev ? { ...prev, remainingSeconds: Math.max(0, prev.remainingSeconds - 1) } : prev));
      }, 1000);
    },
    [clearBreakInterval]
  );

  // Auto-resume once the countdown hits zero.
  useEffect(() => {
    if (breakState && breakState.remainingSeconds <= 0) {
      endBreak();
    }
  }, [breakState, endBreak]);

  const stop = useCallback(() => {
    stoppingRef.current = true;
    clearBreakInterval();
    onBreakRef.current = false;
    setBreakState(null);

    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      // If a break was active, the backend finalizes it automatically.
      ws.send(JSON.stringify({ type: "end" }));
    }
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
  }, [clearBreakInterval]);

  const reset = useCallback(() => {
    setStatus("idle");
    setResult(null);
    setSummary(null);
    setFps(0);
    setBreakState(null);
    lastFrameTimeRef.current = null;
    onBreakRef.current = false;
    clearBreakInterval();
    wsRef.current?.close();
    wsRef.current = null;
  }, [clearBreakInterval]);

  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
      wsRef.current?.close();
      clearBreakInterval();
    };
  }, [clearBreakInterval]);

  return {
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
  };
}
