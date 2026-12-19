"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import type {
  HolisticLandmarker,
  HolisticLandmarkerResult,
} from "@mediapipe/tasks-vision";

// Self-hosted by `npm run setup:mediapipe` (see scripts/setup-mediapipe.mjs).
const WASM_PATH = "/mediapipe/wasm";
const MODEL_PATH = "/mediapipe/holistic_landmarker.task";

interface Detected {
  body: boolean;
  face: boolean;
  leftHand: boolean;
  rightHand: boolean;
}

interface SkeletonOverlayProps {
  videoRef: RefObject<HTMLVideoElement | null>;
  /** Run detection only while the camera is live. */
  active: boolean;
}

/**
 * Draws MediaPipe Holistic landmarks (face, body, arms, hands, fingers) on a
 * canvas laid exactly over the camera video, so the user can see what the
 * detector sees. Purely visual: recognition still runs on the backend, with
 * the same Holistic model family.
 */
export default function SkeletonOverlay({ videoRef, active }: SkeletonOverlayProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [status, setStatus] = useState<"loading" | "running" | "error">("loading");
  const [detected, setDetected] = useState<Detected | null>(null);

  useEffect(() => {
    if (!active) return;
    let cancelled = false;
    let frameId = 0;
    let landmarker: HolisticLandmarker | null = null;

    async function start() {
      const vision = await import("@mediapipe/tasks-vision");
      const fileset = await vision.FilesetResolver.forVisionTasks(WASM_PATH);
      const create = (delegate: "GPU" | "CPU") =>
        vision.HolisticLandmarker.createFromOptions(fileset, {
          baseOptions: { modelAssetPath: MODEL_PATH, delegate },
          runningMode: "VIDEO",
        });
      try {
        landmarker = await create("GPU");
      } catch {
        landmarker = await create("CPU"); // some browsers lack WebGL2 support
      }
      if (cancelled) {
        landmarker.close();
        return;
      }
      setStatus("running");

      const H = vision.HolisticLandmarker;
      let lastVideoTime = -1;
      let lastStatusUpdate = 0;

      const draw = (result: HolisticLandmarkerResult) => {
        const canvas = canvasRef.current;
        const ctx = canvas?.getContext("2d");
        if (!canvas || !ctx) return;
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        const du = new vision.DrawingUtils(ctx);
        const face = result.faceLandmarks[0];
        const pose = result.poseLandmarks[0];
        const left = result.leftHandLandmarks[0];
        const right = result.rightHandLandmarks[0];
        if (face) {
          du.drawConnectors(face, H.FACE_LANDMARKS_CONTOURS, { color: "#e5e7eb", lineWidth: 1 });
        }
        if (pose) {
          du.drawConnectors(pose, H.POSE_CONNECTIONS, { color: "#facc15", lineWidth: 3 });
          du.drawLandmarks(pose, { color: "#facc15", radius: 2 });
        }
        // Person's own left / right hand (the preview is mirrored).
        if (left) {
          du.drawConnectors(left, H.HAND_CONNECTIONS, { color: "#22d3ee", lineWidth: 2 });
          du.drawLandmarks(left, { color: "#0891b2", radius: 2 });
        }
        if (right) {
          du.drawConnectors(right, H.HAND_CONNECTIONS, { color: "#f472b6", lineWidth: 2 });
          du.drawLandmarks(right, { color: "#db2777", radius: 2 });
        }
        const now = performance.now();
        if (now - lastStatusUpdate > 250) {
          lastStatusUpdate = now;
          setDetected({ body: !!pose, face: !!face, leftHand: !!left, rightHand: !!right });
        }
      };

      const loop = () => {
        if (cancelled || !landmarker) return;
        const video = videoRef.current;
        const canvas = canvasRef.current;
        if (video && canvas && video.readyState >= 2 && video.currentTime !== lastVideoTime) {
          lastVideoTime = video.currentTime;
          if (canvas.width !== video.videoWidth) canvas.width = video.videoWidth;
          if (canvas.height !== video.videoHeight) canvas.height = video.videoHeight;
          fitToVisiblePicture(canvas, video);
          // Results are only valid inside the callback.
          landmarker.detectForVideo(video, performance.now(), draw);
        }
        frameId = requestAnimationFrame(loop);
      };
      loop();
    }

    start().catch((err) => {
      console.error("Skeleton overlay failed to start", err);
      if (!cancelled) setStatus("error");
    });

    return () => {
      cancelled = true;
      cancelAnimationFrame(frameId);
      landmarker?.close();
      setStatus("loading");
      setDetected(null);
    };
  }, [active, videoRef]);

  return (
    <>
      <canvas
        ref={canvasRef}
        // Mirrored like the camera preview so the skeleton sits on the body.
        className="absolute pointer-events-none -scale-x-100"
      />
      <OverlayStatus status={status} detected={detected} />
    </>
  );
}

/**
 * The video uses object-contain, so its picture is letterboxed inside the
 * element. Place the canvas over the visible picture only (the video element
 * must be absolutely positioned at the parent's origin, filling it).
 */
function fitToVisiblePicture(canvas: HTMLCanvasElement, video: HTMLVideoElement) {
  const scale = Math.min(
    video.clientWidth / video.videoWidth,
    video.clientHeight / video.videoHeight
  );
  const w = video.videoWidth * scale;
  const h = video.videoHeight * scale;
  const style = {
    left: `${video.offsetLeft + (video.clientWidth - w) / 2}px`,
    top: `${video.offsetTop + (video.clientHeight - h) / 2}px`,
    width: `${w}px`,
    height: `${h}px`,
  };
  for (const [k, v] of Object.entries(style)) {
    const key = k as "left" | "top" | "width" | "height";
    if (canvas.style[key] !== v) canvas.style[key] = v;
  }
}

function OverlayStatus({
  status,
  detected,
}: {
  status: "loading" | "running" | "error";
  detected: Detected | null;
}) {
  const base =
    "absolute top-2 left-1/2 -translate-x-1/2 text-[11px] text-white bg-black/60 rounded-lg px-2 py-1 whitespace-nowrap";
  if (status === "loading") return <div className={base}>Loading skeleton…</div>;
  if (status === "error") {
    return (
      <div className={base}>
        Skeleton unavailable — run <code>npm run setup:mediapipe</code>
      </div>
    );
  }
  if (!detected) return null;
  const item = (label: string, ok: boolean) => (
    <span className={ok ? "text-green-300" : "text-red-300"}>
      {ok ? "✓" : "✗"} {label}
    </span>
  );
  return (
    <div className={`${base} flex gap-2`}>
      {item("Body", detected.body)}
      {item("Face", detected.face)}
      {item("Left hand", detected.leftHand)}
      {item("Right hand", detected.rightHand)}
    </div>
  );
}
