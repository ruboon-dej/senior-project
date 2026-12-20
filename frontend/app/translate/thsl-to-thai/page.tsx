"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import {
  translateThSLToThai,
  saveTestClip,
  ApiError,
  type SignCandidate,
  type ThSLToThaiResult,
} from "@/lib/api";
import AttachFileModal from "@/components/AttachFileModal";
import CameraCaptureModal from "@/components/CameraCaptureModal";

export default function ThSLToThaiPage() {
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [video, setVideo] = useState<File | Blob | null>(null);
  /** Dictionary sign whose reference video is shown */
  const [reference, setReference] = useState<SignCandidate | null>(null);
  const [clipLabel, setClipLabel] = useState("");
  const [clipStatus, setClipStatus] = useState<string | null>(null);
  const [isSavingClip, setIsSavingClip] = useState(false);
  const [result, setResult] = useState<ThSLToThaiResult | null>(null);
  /** Index of the chosen candidate for each recognized sign */
  const [choices, setChoices] = useState<number[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showAttachModal, setShowAttachModal] = useState(false);
  const [showCameraModal, setShowCameraModal] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  async function handleVideo(file: File | Blob) {
    setPreviewUrl(URL.createObjectURL(file));
    setVideo(file);
    setReference(null);
    setClipStatus(null);
    setResult(null);
    setIsLoading(true);
    setError(null);
    try {
      const res = await translateThSLToThai(file);
      setResult(res);
      setChoices(res.signs.map(() => 0));
      setReference(res.signs[0]?.candidates[0] ?? null);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Could not reach the translation backend."
      );
    } finally {
      setIsLoading(false);
    }
  }

  async function handleSaveClip() {
    if (!video || !clipLabel.trim()) return;
    setIsSavingClip(true);
    setClipStatus(null);
    try {
      const saved = await saveTestClip(video, clipLabel);
      setClipStatus(`Saved test clip ${saved.id} (${saved.words.join(" ")})`);
      setClipLabel("");
    } catch (err) {
      setClipStatus(
        err instanceof ApiError ? err.message : "Could not save the test clip."
      );
    } finally {
      setIsSavingClip(false);
    }
  }

  function speakWithBrowser(text: string) {
    if (!("speechSynthesis" in window)) return;
    const synth = window.speechSynthesis;
    const voices = synth.getVoices();
    if (
      voices.length > 0 &&
      !voices.some((v) => v.lang.toLowerCase().startsWith("th"))
    ) {
      setError("No Thai voice is installed on this device.");
      return;
    }
    synth.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.lang = "th-TH";
    synth.speak(utterance);
  }

  async function handleSpeak(text: string) {
    if (!text.trim()) return;
    audioRef.current?.pause();
    const base =
      process.env.NEXT_PUBLIC_TTS_URL ??
      `http://${window.location.hostname}:8001`;
    try {
      const res = await fetch(`${base}/tts`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (!res.ok) throw new Error(`TTS ${res.status}`);
      const url = URL.createObjectURL(await res.blob());
      const audio = new Audio(url);
      audio.onended = () => URL.revokeObjectURL(url);
      audioRef.current = audio;
      setError(null);
      await audio.play();
    } catch {
      speakWithBrowser(text);
    }
  }

  // The user can swap a sign for one of its alternatives; the Thai output
  // follows the chosen words in signing order.
  const resultText = result
    ? result.signs.map((s, i) => s.candidates[choices[i] ?? 0].text).join("")
    : null;

  return (
    <div className="max-w-5xl mx-auto px-4 py-6">
      <Link href="/" className="text-sm text-gray-500 hover:underline">
        &larr; Back
      </Link>

      <div className="flex items-center justify-between mt-2 mb-6">
        <h1 className="text-xl font-semibold">ThSL → Thai</h1>
        <Link
          href="/translate/thsl-to-thai/teach"
          className="text-sm rounded-lg border px-3 py-1.5 hover:bg-gray-50"
        >
          Teach signs →
        </Link>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Input panel: attach file or record */}
        <div className="rounded-2xl border bg-white p-4 flex flex-col min-h-[320px]">
          <div className="text-xs font-medium text-gray-400 mb-2">
            {previewUrl
              ? "ATTACHED VIDEO"
              : "PLEASE CAPTURE A VIDEO OR ATTACH A FILE"}
          </div>
          <div className="flex-1 rounded-xl border-2 border-dashed border-gray-200 flex flex-col items-center justify-center overflow-hidden">
            {previewUrl ? (
              <video
                src={previewUrl}
                controls
                className="w-full h-full object-contain"
              />
            ) : (
              <div className="text-center text-gray-400 px-6">
                <div className="text-3xl mb-2">📎</div>
                <p className="text-sm">
                  Attach a video or record one with your camera
                </p>
              </div>
            )}
          </div>
          <div className="flex items-center justify-between mt-2 pt-2 border-t">
            <span className="text-xs text-gray-400">MP4 / MOV, max 15s</span>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowAttachModal(true)}
                title="Attach a video file"
                className="w-9 h-9 rounded-full flex items-center justify-center border bg-gray-50 text-gray-500 hover:bg-gray-100"
              >
                📎
              </button>
              <button
                onClick={() => setShowCameraModal(true)}
                title="Record with camera"
                className="w-9 h-9 rounded-full flex items-center justify-center border bg-gray-50 text-gray-500 hover:bg-gray-100"
              >
                📷
              </button>
            </div>
          </div>
        </div>

        {/* Output panel */}
        <div className="rounded-2xl border bg-white p-4 flex flex-col min-h-[320px]">
          <div className="text-xs font-medium text-gray-400 mb-2">
            THAI OUTPUT
          </div>
          <div className="flex-1 rounded-xl bg-gray-50 p-4 flex flex-col items-center justify-center text-center gap-4">
            {isLoading && (
              <span className="text-gray-400 text-sm animate-pulse">
                Recognizing signs…
              </span>
            )}
            {!isLoading && !result && (
              <span className="text-gray-300 text-sm">
                Recognized Thai text will appear here
              </span>
            )}
            {!isLoading && result && (
              <>
                <div className="flex items-center justify-center gap-3">
                  <p className="text-lg">{resultText}</p>
                  <button
                    onClick={() => handleSpeak(resultText ?? "")}
                    title="Read the Thai text aloud"
                    className="w-9 h-9 shrink-0 rounded-full flex items-center justify-center border bg-white text-gray-500 hover:bg-gray-100"
                  >
                    🔊
                  </button>
                </div>
                {result.confidence != null && (
                  <p className="text-xs text-gray-400">
                    Match score {Math.round(result.confidence * 100)}%
                  </p>
                )}
                <div className="w-full text-left space-y-2">
                  {result.signs.map((sign, i) => (
                    <div key={i} className="text-sm">
                      <span className="text-xs text-gray-400 mr-2">
                        Sign {i + 1} ({sign.startSec.toFixed(1)}–
                        {sign.endSec.toFixed(1)}s)
                      </span>
                      <div className="flex flex-wrap gap-1 mt-1">
                        {sign.candidates.map((c, j) => (
                          <button
                            key={c.gloss}
                            onClick={() => {
                              setChoices((prev) =>
                                prev.map((v, k) => (k === i ? j : v))
                              );
                              setReference(c);
                            }}
                            title={c.meaning ? `${c.gloss}: ${c.meaning}` : c.gloss}
                            aria-pressed={choices[i] === j}
                            className={`px-2 py-0.5 rounded-full border text-xs ${
                              choices[i] === j
                                ? "bg-gray-800 text-white border-gray-800"
                                : "bg-white text-gray-600 hover:bg-gray-100"
                            }`}
                          >
                            {c.text} {Math.round(c.score * 100)}%
                            {c.personal && (
                              <span title="Matched your own taught example"> ★</span>
                            )}
                          </button>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
                {result.warnings.length > 0 && (
                  <ul className="w-full text-left text-xs text-amber-600 list-disc pl-4">
                    {result.warnings.map((w) => (
                      <li key={w}>{w}</li>
                    ))}
                  </ul>
                )}
              </>
            )}
          </div>
        </div>
      </div>

      {error && (
        <p className="mt-4 text-sm text-red-500">{error}</p>
      )}

      {video && !isLoading && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-4">
          {/* Dictionary video of the selected sign, to compare with yours */}
          <div className="rounded-2xl border bg-white p-4">
            <div className="text-xs font-medium text-gray-400 mb-2">
              DICTIONARY REFERENCE
            </div>
            {reference ? (
              <>
                <p className="text-sm">
                  {reference.text}{" "}
                  <span className="text-gray-400">({reference.gloss})</span>
                </p>
                {reference.meaning && (
                  <p className="text-xs text-gray-500 mb-2">{reference.meaning}</p>
                )}
                {reference.referenceUrl ? (
                  <video
                    key={reference.referenceUrl}
                    src={reference.referenceUrl}
                    controls
                    autoPlay
                    muted
                    loop
                    className="w-full rounded-xl bg-black"
                  />
                ) : (
                  <p className="text-xs text-gray-400">
                    No dictionary video for this sign.
                  </p>
                )}
              </>
            ) : (
              <p className="text-xs text-gray-400">
                Click a recognized word to see its dictionary video.
              </p>
            )}
          </div>

          {/* Save this recording with the intended words, for accuracy tests */}
          <div className="rounded-2xl border bg-white p-4">
            <div className="text-xs font-medium text-gray-400 mb-2">
              SAVE AS TEST CLIP
            </div>
            <p className="text-xs text-gray-500 mb-2">
              Type the words you actually signed, in order, separated by
              spaces. Saved only on this computer (backend/test_clips/).
            </p>
            <div className="flex gap-2">
              <input
                value={clipLabel}
                onChange={(e) => setClipLabel(e.target.value)}
                placeholder="เช่น แม่ กิน ข้าว"
                aria-label="Words you signed"
                className="flex-1 min-w-0 rounded-lg border px-3 py-1.5 text-sm"
              />
              <button
                onClick={handleSaveClip}
                disabled={!clipLabel.trim() || isSavingClip}
                className="rounded-lg border px-3 py-1.5 text-sm bg-gray-800 text-white disabled:opacity-40"
              >
                {isSavingClip ? "Saving…" : "Save"}
              </button>
            </div>
            {clipStatus && (
              <p className="text-xs text-gray-500 mt-2">{clipStatus}</p>
            )}
          </div>
        </div>
      )}

      <AttachFileModal
        open={showAttachModal}
        onClose={() => setShowAttachModal(false)}
        accept="video/mp4,video/quicktime"
        title="Attach a file (MP4 and MOV only)"
        note="The video could only be at most 15 seconds long."
        maxDurationSeconds={15}
        onFileSelected={handleVideo}
      />

      <CameraCaptureModal
        open={showCameraModal}
        onClose={() => setShowCameraModal(false)}
        onCapture={handleVideo}
      />
    </div>
  );
}
