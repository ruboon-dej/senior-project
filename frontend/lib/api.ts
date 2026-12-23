/**
 * Central place for all calls to the backend.
 *
 * See /backend/routers/translate.py for the matching endpoints. These
 * function signatures and return shapes are the "contract" between the
 * frontend and the backend.
 */

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export interface ThaiToThSLResult {
  /** The recognized/normalized Thai input echoed back */
  inputText: string;
  /** The gloss sequence the model produced (for debugging / captions) */
  glosses: string[];
  /** URL of the generated (or mock) ThSL video to embed */
  videoUrl: string;
}

export interface SignCandidate {
  /** Dictionary gloss (pose file name) */
  gloss: string;
  /** Thai word for the gloss */
  text: string;
  /** Relative similarity among this sign's candidates (0-1, sums to 1) */
  score: number;
  /** English meaning from the e-TSL dictionary (tells senses apart) */
  meaning?: string | null;
  /** e-TSL dictionary video of this sign, if available */
  referenceUrl?: string | null;
  /** True when the best match was one of the user's own taught examples */
  personal?: boolean;
}

/** A recognizable dictionary sign (for teach mode) */
export interface SignEntry {
  gloss: string;
  text: string;
  /** English headword, e.g. "think" */
  english?: string | null;
  meaning?: string | null;
  referenceUrl?: string | null;
  /** How many personal examples the user has taught for this sign */
  personalCount: number;
}

export interface RecognizedSign {
  startSec: number;
  endSec: number;
  gloss: string;
  text: string;
  score: number;
  /** Best matches first; candidates[0] is the chosen sign */
  candidates: SignCandidate[];
}

export interface ThSLToThaiResult {
  /** The predicted Thai sentence */
  text: string;
  /** Confidence score 0-1, if the model provides one */
  confidence?: number;
  /** Recognized gloss sequence in signing order */
  glosses: string[];
  /** One entry per recognized sign, with alternatives */
  signs: RecognizedSign[];
  framesProcessed: number;
  warnings: string[];
}

class ApiError extends Error {
  constructor(message: string, public status?: number) {
    super(message);
    this.name = "ApiError";
  }
}

async function handleResponse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new ApiError(
      `Request failed (${res.status}): ${body || res.statusText}`,
      res.status
    );
  }
  return res.json() as Promise<T>;
}

/** Thai text (or transcribed speech) -> ThSL video */
export async function translateThaiToThSL(
  text: string
): Promise<ThaiToThSLResult> {
  const res = await fetch(`${API_BASE_URL}/api/translate/thai-to-thsl`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  return handleResponse<ThaiToThSLResult>(res);
}

export interface ExtractedPdfText {
  text: string;
  truncated: boolean;
}

/** PDF with a text layer -> the start of its text, ready for translation */
export async function extractPdfText(file: File): Promise<ExtractedPdfText> {
  const formData = new FormData();
  formData.append("file", file, file.name);
  const res = await fetch(`${API_BASE_URL}/api/translate/extract-pdf`, {
    method: "POST",
    body: formData,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new ApiError(
      body?.detail ?? `Request failed (${res.status})`,
      res.status
    );
  }
  return res.json() as Promise<ExtractedPdfText>;
}

function uploadName(file: File | Blob): string {
  // The backend picks the decoder from the file extension.
  if (file instanceof File) return file.name;
  return file.type.includes("mp4") ? "input.mp4" : "input.webm";
}

/** ThSL video (uploaded file or recorded blob) -> Thai text */
export async function translateThSLToThai(
  file: File | Blob
): Promise<ThSLToThaiResult> {
  const formData = new FormData();
  formData.append("video", file, uploadName(file));

  const res = await fetch(`${API_BASE_URL}/api/translate/thsl-to-thai`, {
    method: "POST",
    body: formData,
  });
  return handleResponse<ThSLToThaiResult>(res);
}

/**
 * Save a recording + the words actually signed (space-separated Thai) as a
 * local test clip, used to measure recognition accuracy.
 */
export async function saveTestClip(
  file: File | Blob,
  label: string
): Promise<{ id: string; words: string[] }> {
  const formData = new FormData();
  formData.append("video", file, uploadName(file));
  formData.append("label", label);
  const res = await fetch(
    `${API_BASE_URL}/api/translate/thsl-to-thai/test-clips`,
    { method: "POST", body: formData }
  );
  return handleResponse(res);
}

/** All recognizable signs, with personal-example counts */
export async function listSigns(): Promise<SignEntry[]> {
  const res = await fetch(`${API_BASE_URL}/api/translate/signs`);
  return handleResponse(res);
}

/** Teach mode: store a recording of one sign as the user's own example */
export async function teachSign(
  file: File | Blob,
  gloss: string
): Promise<{ gloss: string; count: number }> {
  const formData = new FormData();
  formData.append("video", file, uploadName(file));
  formData.append("gloss", gloss);
  const res = await fetch(
    `${API_BASE_URL}/api/translate/thsl-to-thai/personal-signs`,
    { method: "POST", body: formData }
  );
  return handleResponse(res);
}

/** Delete all personal examples of one sign */
export async function forgetSign(
  gloss: string
): Promise<{ gloss: string; count: number }> {
  const res = await fetch(
    `${API_BASE_URL}/api/translate/thsl-to-thai/personal-signs/${encodeURIComponent(gloss)}`,
    { method: "DELETE" }
  );
  return handleResponse(res);
}

export { ApiError };
