"use client";

import { useEffect, useRef, useState } from "react";
import Modal from "./Modal";
import SkeletonOverlay from "./SkeletonOverlay";

/** Recordings longer than this are stopped automatically (backend limit). */
const MAX_RECORD_SECONDS = 15;

/** Safari only records MP4; Chrome/Firefox record WebM. */
function pickMimeType(): string {
  const types = ["video/webm;codecs=vp8", "video/webm", "video/mp4"];
  return types.find((t) => MediaRecorder.isTypeSupported(t)) ?? "";
}

interface CameraCaptureModalProps {
  open: boolean;
  onClose: () => void;
  onCapture: (blob: Blob) => void;
}

export default function CameraCaptureModal({
  open,
  onClose,
  onCapture,
}: CameraCaptureModalProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const [recordError, setRecordError] = useState<string | null>(null);

  const [status, setStatus] = useState<
    "starting" | "ready" | "recording" | "denied"
  >("starting");

  useEffect(() => {
    if (!open) return;

    let cancelled = false;
    setStatus("starting");

    navigator.mediaDevices
      .getUserMedia({ video: true, audio: false })
      .then((stream) => {
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) videoRef.current.srcObject = stream;
        setStatus("ready");
      })
      .catch(() => setStatus("denied"));

    return () => {
      cancelled = true;
      stopTimer();
      streamRef.current?.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    };
  }, [open]);

  function startRecording() {
    if (!streamRef.current) return;
    chunksRef.current = [];
    setRecordError(null);
    const stream = streamRef.current;
    const track = stream.getVideoTracks()[0];
    if (
      !track ||
      track.readyState !== "live" ||
      !videoRef.current ||
      videoRef.current.videoWidth === 0
    ) {
      setRecordError(
        "The camera is not sending video. Close other apps that use the camera, then reopen this window."
      );
      return;
    }
    let recorder: MediaRecorder | null = null;
    const types = Array.from(new Set([pickMimeType(), "video/webm", ""]));
    for (const type of types) {
      try {
        const candidate = new MediaRecorder(
          stream,
          type ? { mimeType: type } : undefined
        );
        candidate.ondataavailable = (e) => {
          if (e.data.size > 0) chunksRef.current.push(e.data);
        };
        candidate.onstop = () => {
          const blob = new Blob(chunksRef.current, {
            type: candidate.mimeType || type || "video/webm",
          });
          onCapture(blob);
          handleClose();
        };
        candidate.start();
        recorder = candidate;
        break;
      } catch {
        recorder = null;
      }
    }
    if (!recorder) {
      setRecordError(
        "Recording is not supported with this camera or browser. Try attaching a video file instead."
      );
      return;
    }
    recorderRef.current = recorder;
    setStatus("recording");

    const startedAt = Date.now();
    setElapsed(0);
    timerRef.current = setInterval(() => {
      const seconds = (Date.now() - startedAt) / 1000;
      setElapsed(Math.floor(seconds));
      if (seconds >= MAX_RECORD_SECONDS) stopRecording();
    }, 250);
  }

  function stopTimer() {
    if (timerRef.current) clearInterval(timerRef.current);
    timerRef.current = null;
  }

  function stopRecording() {
    stopTimer();
    if (recorderRef.current?.state === "recording") recorderRef.current.stop();
  }

  function handleClose() {
    stopTimer();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    onClose();
  }

  return (
    <Modal open={open} onClose={handleClose} fullScreen>
      <button
        onClick={handleClose}
        className="absolute top-4 left-4 z-10 text-white text-xl"
        aria-label="Back"
      >
        &larr;
      </button>

      <div className="flex-1 min-h-0 overflow-hidden relative flex items-center justify-center bg-gray-900">
        {status === "denied" && (
          <p className="text-white text-sm px-6 text-center">
            Camera access was denied. Please allow camera access and try
            again.
          </p>
        )}
        {status === "starting" && (
          <p className="text-white text-sm">Turning on camera…</p>
        )}
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          // Mirrored preview only; the recording itself is not flipped.
          className={`absolute inset-0 w-full h-full object-contain -scale-x-100 ${
            status === "ready" || status === "recording" ? "block" : "hidden"
          }`}
        />
        <SkeletonOverlay
          videoRef={videoRef}
          active={status === "ready" || status === "recording"}
        />
        {recordError && (
          <p className="absolute top-14 left-1/2 -translate-x-1/2 w-[90%] max-w-md text-center text-white text-xs bg-red-600/90 px-3 py-2 rounded-xl">
            {recordError}
          </p>
        )}
        {status === "recording" && (
          <span className="absolute top-4 right-4 flex items-center gap-2 text-white text-xs bg-red-500/80 px-2 py-1 rounded-full">
            <span className="w-2 h-2 rounded-full bg-white animate-pulse" />
            Recording {elapsed}s / {MAX_RECORD_SECONDS}s
          </span>
        )}
        {(status === "ready" || status === "recording") && (
          <p className="absolute bottom-4 left-1/2 -translate-x-1/2 w-[90%] max-w-md text-center text-white text-xs bg-black/60 px-3 py-2 rounded-xl">
            Keep your shoulders and both hands in view. Lower your hands
            briefly between signs.
          </p>
        )}
      </div>

      <div className="py-4 flex items-center justify-center bg-black">
        <button
          onClick={status === "recording" ? stopRecording : startRecording}
          disabled={status !== "ready" && status !== "recording"}
          className={`w-14 h-14 rounded-full border-4 border-white flex items-center justify-center disabled:opacity-30`}
          aria-label={status === "recording" ? "Stop recording" : "Start recording"}
        >
          <span
            className={
              status === "recording"
                ? "w-5 h-5 bg-red-500 rounded-sm"
                : "w-10 h-10 bg-red-500 rounded-full"
            }
          />
        </button>
      </div>
    </Modal>
  );
}
