"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import {
  listSigns,
  teachSign,
  forgetSign,
  ApiError,
  type SignEntry,
} from "@/lib/api";
import CameraCaptureModal from "@/components/CameraCaptureModal";

const MAX_RESULTS = 60;

/**
 * Teach mode: record your own example of a dictionary sign. Recognition then
 * matches against your examples as well as the single e-TSL video, which is
 * what makes it work for your signing style.
 */
export default function TeachSignsPage() {
  const [signs, setSigns] = useState<SignEntry[]>([]);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [onlyTaught, setOnlyTaught] = useState(false);
  const [selected, setSelected] = useState<SignEntry | null>(null);
  const [showCamera, setShowCamera] = useState(false);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  useEffect(() => {
    listSigns()
      .then(setSigns)
      .catch((err) =>
        setLoadError(
          err instanceof ApiError ? err.message : "Could not reach the backend."
        )
      );
  }, []);

  const taughtCount = signs.filter((s) => s.personalCount > 0).length;

  const results = useMemo(() => {
    const q = query.trim().toLowerCase();
    const pool = signs.filter((s) => !onlyTaught || s.personalCount > 0);
    if (!q) return pool.slice(0, MAX_RESULTS);
    // Rank: exact Thai/English word, then prefix, then contains, then meaning.
    const rank = (s: SignEntry) => {
      const words = [s.text, s.gloss, s.english ?? ""].map((w) => w.toLowerCase().trim());
      if (words.includes(q)) return 0;
      if (words.some((w) => w.startsWith(q))) return 1;
      if (words.some((w) => w.includes(q))) return 2;
      if ((s.meaning ?? "").toLowerCase().includes(q)) return 3;
      return -1;
    };
    return pool
      .map((s) => ({ s, r: rank(s) }))
      .filter((x) => x.r >= 0)
      .sort((a, b) => a.r - b.r)
      .slice(0, MAX_RESULTS)
      .map((x) => x.s);
  }, [signs, query, onlyTaught]);

  function updateCount(gloss: string, count: number) {
    setSigns((prev) =>
      prev.map((s) => (s.gloss === gloss ? { ...s, personalCount: count } : s))
    );
    setSelected((prev) =>
      prev && prev.gloss === gloss ? { ...prev, personalCount: count } : prev
    );
  }

  function select(sign: SignEntry) {
    setSelected(sign);
    setStatus(null);
    setConfirmDelete(false);
  }

  async function handleRecording(video: Blob) {
    if (!selected) return;
    const gloss = selected.gloss;
    setBusy(true);
    setStatus("Saving your example…");
    try {
      const res = await teachSign(video, gloss);
      updateCount(gloss, res.count);
      setStatus(`Saved. ${selected.text} now has ${res.count} example(s) of yours.`);
    } catch (err) {
      setStatus(err instanceof ApiError ? err.message : "Could not save the example.");
    } finally {
      setBusy(false);
    }
  }

  async function handleDelete() {
    if (!selected) return;
    setBusy(true);
    try {
      await forgetSign(selected.gloss);
      updateCount(selected.gloss, 0);
      setStatus(`Deleted your examples of ${selected.text}.`);
    } catch (err) {
      setStatus(err instanceof ApiError ? err.message : "Could not delete.");
    } finally {
      setBusy(false);
      setConfirmDelete(false);
    }
  }

  return (
    <div className="max-w-5xl mx-auto px-4 py-6">
      <Link href="/translate/thsl-to-thai" className="text-sm text-gray-500 hover:underline">
        &larr; Back to ThSL → Thai
      </Link>
      <h1 className="text-xl font-semibold mt-2">Teach signs</h1>
      <p className="text-sm text-gray-500 mt-1 mb-6">
        Record yourself signing a word once or twice. Recognition then compares
        against your own examples, which is far more accurate than the single
        dictionary video. You have taught {taughtCount} word
        {taughtCount === 1 ? "" : "s"}.
      </p>

      {loadError && <p className="text-sm text-red-500 mb-4">{loadError}</p>}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {/* Word search */}
        <div className="rounded-2xl border bg-white p-4 flex flex-col min-h-[420px]">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="ค้นหาคำ / search a word or meaning"
            aria-label="Search signs"
            className="rounded-lg border px-3 py-2 text-sm"
          />
          <label className="flex items-center gap-2 text-xs text-gray-500 mt-2">
            <input
              type="checkbox"
              checked={onlyTaught}
              onChange={(e) => setOnlyTaught(e.target.checked)}
            />
            Show only words I have taught
          </label>
          <ul className="mt-3 flex-1 overflow-y-auto max-h-[480px] divide-y">
            {results.map((s) => (
              <li key={s.gloss}>
                <button
                  onClick={() => select(s)}
                  className={`w-full text-left px-2 py-2 text-sm flex items-center justify-between gap-2 hover:bg-gray-50 ${
                    selected?.gloss === s.gloss ? "bg-gray-100" : ""
                  }`}
                >
                  <span className="min-w-0">
                    <span>{s.text}</span>
                    {s.gloss !== s.text && (
                      <span className="text-gray-400 text-xs ml-1">({s.gloss})</span>
                    )}
                    {s.english && (
                      <span className="text-gray-500 text-xs ml-1">· {s.english}</span>
                    )}
                    {s.meaning && (
                      <span className="block text-xs text-gray-400 truncate">
                        {s.meaning}
                      </span>
                    )}
                  </span>
                  {s.personalCount > 0 && (
                    <span className="shrink-0 text-xs rounded-full bg-green-100 text-green-700 px-2 py-0.5">
                      taught ×{s.personalCount}
                    </span>
                  )}
                </button>
              </li>
            ))}
            {signs.length > 0 && results.length === 0 && (
              <li className="text-sm text-gray-400 px-2 py-4">No matching words.</li>
            )}
          </ul>
        </div>

        {/* Selected word: reference + record */}
        <div className="rounded-2xl border bg-white p-4 flex flex-col min-h-[420px]">
          {!selected ? (
            <p className="text-sm text-gray-400 m-auto">
              Choose a word on the left to teach it.
            </p>
          ) : (
            <>
              <p className="text-lg">
                {selected.text}{" "}
                <span className="text-sm text-gray-400">({selected.gloss})</span>
              </p>
              {selected.meaning && (
                <p className="text-xs text-gray-500">{selected.meaning}</p>
              )}
              {selected.referenceUrl ? (
                <video
                  key={selected.referenceUrl}
                  src={selected.referenceUrl}
                  controls
                  autoPlay
                  muted
                  loop
                  className="w-full rounded-xl bg-black mt-3"
                />
              ) : (
                <p className="text-xs text-gray-400 mt-3">No dictionary video for this sign.</p>
              )}
              <p className="text-xs text-gray-500 mt-3">
                Watch the dictionary video, then record one sign: start with
                your hands down, sign once, and lower your hands again.
              </p>
              <div className="flex flex-wrap items-center gap-2 mt-3">
                <button
                  onClick={() => setShowCamera(true)}
                  disabled={busy}
                  className="rounded-lg px-3 py-1.5 text-sm bg-gray-800 text-white disabled:opacity-40"
                >
                  📷 Record an example
                </button>
                <span className="text-xs text-gray-500">
                  Your examples: {selected.personalCount}
                </span>
                {selected.personalCount > 0 &&
                  (confirmDelete ? (
                    <span className="flex items-center gap-2 text-xs">
                      Delete all your examples of {selected.text}?
                      <button
                        onClick={handleDelete}
                        disabled={busy}
                        className="rounded px-2 py-1 bg-red-600 text-white"
                      >
                        Delete
                      </button>
                      <button
                        onClick={() => setConfirmDelete(false)}
                        className="rounded px-2 py-1 border"
                      >
                        Cancel
                      </button>
                    </span>
                  ) : (
                    <button
                      onClick={() => setConfirmDelete(true)}
                      disabled={busy}
                      className="text-xs text-red-600 hover:underline"
                    >
                      Delete my examples
                    </button>
                  ))}
              </div>
              {status && <p className="text-xs text-gray-600 mt-3">{status}</p>}
            </>
          )}
        </div>
      </div>

      <CameraCaptureModal
        open={showCamera}
        onClose={() => setShowCamera(false)}
        onCapture={handleRecording}
      />
    </div>
  );
}
