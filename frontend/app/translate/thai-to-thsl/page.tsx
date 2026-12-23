"use client";

import Link from "next/link";
import { Suspense, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { translateThaiToThSL, extractPdfText, ApiError } from "@/lib/api";
import AttachFileModal from "@/components/AttachFileModal";

interface SpeechRecognitionLike {
  lang: string;
  interimResults: boolean;
  continuous: boolean;
  onresult:
    | ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void)
    | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

function ThaiToThSLPageInner() {
  const searchParams = useSearchParams();
  const characterId = searchParams.get("character");

  const [inputText, setInputText] = useState("");
  const [videoUrl, setVideoUrl] = useState<string | null>(null);
  const [glosses, setGlosses] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const [showAttachModal, setShowAttachModal] = useState(false);
  const [pdfNote, setPdfNote] = useState<string | null>(null);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  async function runTranslation(text: string) {
    if (!text.trim()) {
      setVideoUrl(null);
      setGlosses([]);
      return;
    }
    setIsLoading(true);
    setError(null);
    try {
      const result = await translateThaiToThSL(text);
      setVideoUrl(result.videoUrl);
      setGlosses(result.glosses);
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

  function handleChange(value: string) {
    setInputText(value);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => runTranslation(value), 600);
  }

  function handleMicClick() {
    if (isRecording) {
      recognitionRef.current?.stop();
      return;
    }
    const w = window as unknown as {
      SpeechRecognition?: new () => SpeechRecognitionLike;
      webkitSpeechRecognition?: new () => SpeechRecognitionLike;
    };
    const Ctor = w.SpeechRecognition ?? w.webkitSpeechRecognition;
    if (!Ctor) {
      setError("Speech recognition is not supported in this browser. Use Chrome.");
      return;
    }
    const recognition = new Ctor();
    recognition.lang = "th-TH";
    recognition.interimResults = true;
    recognition.continuous = false;
    const base = inputText;
    recognition.onresult = (e) => {
      const transcript = Array.from(e.results)
        .map((r) => r[0].transcript)
        .join("");
      handleChange(base + transcript);
    };
    recognition.onerror = (e) => {
      setError(
        e.error === "not-allowed"
          ? "Microphone permission was denied."
          : `Speech recognition error: ${e.error}`
      );
      setIsRecording(false);
    };
    recognition.onend = () => {
      setIsRecording(false);
      recognitionRef.current = null;
    };
    recognitionRef.current = recognition;
    setError(null);
    setIsRecording(true);
    recognition.start();
  }

  async function handleSpeak() {
    const text = inputText.trim();
    if (!text) return;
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
      speakWithBrowser();
    }
  }

  function speakWithBrowser() {
    if (!inputText.trim() || !("speechSynthesis" in window)) return;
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
    const utterance = new SpeechSynthesisUtterance(inputText);
    utterance.lang = "th-TH";
    synth.speak(utterance);
  }

  async function handlePdfSelected(file: File) {
    setError(null);
    setPdfNote(null);
    try {
      const { text, truncated } = await extractPdfText(file);
      handleChange(text);
      setPdfNote(
        truncated
          ? `Showing the first ${text.length} characters of "${file.name}". Edit the text above to translate a different part.`
          : `Text read from "${file.name}".`
      );
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not read the PDF."
      );
    }
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-6">
      <div className="flex items-center justify-between mb-2">
        <Link href="/" className="text-sm text-gray-500 hover:underline">
          &larr; Back
        </Link>
        {characterId && (
          <span className="text-xs text-gray-400">
            Signing as: Character {characterId}
          </span>
        )}
      </div>

      <h1 className="text-xl font-semibold mb-6">Thai → ThSL</h1>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Input panel */}
        <div className="rounded-2xl border bg-white p-4 flex flex-col min-h-[320px]">
          <div className="text-xs font-medium text-gray-400 mb-2">INPUT</div>
          <textarea
            className="flex-1 resize-none outline-none text-lg placeholder:text-gray-300"
            placeholder="พิมพ์ข้อความภาษาไทยที่นี่..."
            value={inputText}
            onChange={(e) => handleChange(e.target.value)}
          />
          <div className="flex items-center justify-between mt-2 pt-2 border-t">
            <span className="text-xs text-gray-400">
              {inputText.length} characters
            </span>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowAttachModal(true)}
                title="Attach a PDF"
                className="w-9 h-9 rounded-full flex items-center justify-center border bg-gray-50 text-gray-500 hover:bg-gray-100"
              >
                📎
              </button>
              <button
                onClick={handleMicClick}
                title="Speak instead of typing"
                className={`w-9 h-9 rounded-full flex items-center justify-center border transition ${
                  isRecording
                    ? "bg-red-500 text-white border-red-500"
                    : "bg-gray-50 text-gray-500 hover:bg-gray-100"
                }`}
              >
                🎤
              </button>
            </div>
          </div>
        </div>

        {/* Output panel */}
        <div className="rounded-2xl border bg-white p-4 flex flex-col min-h-[320px]">
          <div className="text-xs font-medium text-gray-400 mb-2">
            EMBEDDED VIDEO PLAYER
          </div>
          <div className="flex-1 rounded-xl bg-gray-900 flex items-center justify-center overflow-hidden relative">
            {isLoading && (
              <span className="text-white text-sm animate-pulse">
                Generating sign video…
              </span>
            )}
            {!isLoading && !videoUrl && (
              <span className="text-gray-400 text-sm px-6 text-center">
                Your translated ThSL video will appear here
              </span>
            )}
            {!isLoading && videoUrl && (
              <video
                key={videoUrl}
                src={videoUrl}
                controls
                autoPlay
                className="w-full h-full object-contain"
              />
            )}
          </div>
          <div className="flex items-center justify-between mt-2 pt-2 border-t">
            <span className="text-xs text-gray-400">
              {glosses.length > 0
                ? `Glosses: ${glosses.join(" · ")}`
                : "Speaker reads the Thai text aloud"}
            </span>
            <button
              onClick={handleSpeak}
              title="Read the Thai text aloud"
              className="w-9 h-9 rounded-full flex items-center justify-center border bg-gray-50 text-gray-500 hover:bg-gray-100"
            >
              🔊
            </button>
          </div>
        </div>
      </div>

      {pdfNote && <p className="mt-4 text-sm text-gray-500">{pdfNote}</p>}

      {error && (
        <p className="mt-4 text-sm text-red-500">
          {error}
        </p>
      )}

      <AttachFileModal
        open={showAttachModal}
        onClose={() => setShowAttachModal(false)}
        accept="application/pdf"
        title="Attach a file (PDF only)"
        note="Only the written section will be scanned."
        onFileSelected={handlePdfSelected}
      />
    </div>
  );
}

export default function ThaiToThSLPage() {
  return (
    <Suspense fallback={null}>
      <ThaiToThSLPageInner />
    </Suspense>
  );
}
