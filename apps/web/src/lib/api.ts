// Thin client for the FastAPI server (apps/server/signbridge/main.py).
// Keep this file and the server routes in sync: it is the contract between the two halves of the team.
import type { Frame } from "./landmarks";

export interface Recognition {
  gloss: string | null;
  confidence: number;
  source: "template" | "kaggle" | "grok" | "rest" | "none";
}

export interface SignToken {
  gloss: string;
  fingerspell: boolean; // true when no sign exists in our vocabulary: spell it letter by letter
}

async function errorText(r: Response, path: string): Promise<string> {
  const body = await r.text();
  try {
    const parsed = JSON.parse(body) as { detail?: unknown };
    if (typeof parsed.detail === "string") return parsed.detail;
  } catch {
    /* body is not JSON */
  }
  return body ? `${path} ${r.status}: ${body}` : `${path} ${r.status}`;
}

async function post<T>(path: string, body: unknown): Promise<T> {
  const r = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!r.ok) throw new Error(await errorText(r, path));
  return r.json() as Promise<T>;
}

/** One segmented clip -> one gloss. `keyframes` are JPEG data URLs for the Grok vision fallback. */
export const recogniseSign = (frames: Frame[], keyframes: string[] = []) =>
  post<Recognition>("/api/sign/recognise", { frames, keyframes });

/** Save a labelled example of a sign (Record mode). */
export const addTemplate = (gloss: string, frames: Frame[]) =>
  post<{ gloss: string; count: number }>("/api/sign/templates", { gloss, frames });

export const getVocabulary = async () =>
  ((await (await fetch("/api/sign/vocabulary")).json()) as { glosses: string[] }).glosses;

/** Preview only (no call): glosses -> English sentence via Grok. */
export const composeSentence = (glosses: string[], context = "") =>
  post<{ text: string; source: string }>("/api/compose", { glosses, context });

/** Preview only (no call): English -> sign tokens via Grok. */
export const textToSign = (text: string) => post<{ tokens: SignToken[] }>("/api/text-to-sign", { text });

/** The signer finished a sentence. The server turns the glosses into English. Text is not sent: the server writes it. */
export const sendGlosses = (glosses: string[]) => {
  const words = glosses.map((gloss) => gloss.trim()).filter(Boolean);
  if (!words.length) return Promise.reject(new Error("Nothing to send: sign something first."));
  return post<{ text: string; glosses: string[]; source: "grok" | "fallback" | "text" }>("/api/relay/from-signer", {
    glosses: words,
  });
};

/** The caller said `text`. Grok turns it into signs; they also arrive on the relay stream. */
export const sendCallerText = (text: string) => post<{ tokens: SignToken[] }>("/api/relay/to-signer", { text });

/** Clear the conversation between demo runs. */
export const resetRelay = () => post<{ ok: boolean }>("/api/relay/reset", {});

export interface Health {
  ok: boolean;
  sign_language: string;
  spoken_language: string;
  vocabulary: string[];
  lexicon: string[];
  clips: string[];
  grok: boolean;
  mazed: boolean;
  text_model: string;
}

export const getHealth = async () => {
  const r = await fetch("/api/health");
  if (!r.ok) throw new Error(await errorText(r, "/api/health"));
  return r.json() as Promise<Health>;
};

/** Caller utterance: translate to signs and push them onto the signer's relay stream. */
export const sendAsCaller = (text: string) => post<{ tokens: SignToken[] }>("/api/relay/to-signer", { text });

export interface RelayMessage {
  text: string; // plain English: what the caller said, or what the signer meant
  direction: "to_signer" | "from_signer";
  ts: number;
  payload: { tokens?: SignToken[]; glosses?: string[]; source?: string };
}

/** Live feed of the conversation (caller lines arrive with sign tokens already attached). */
export function subscribeRelay(onMessage: (m: RelayMessage) => void): () => void {
  const es = new EventSource("/api/relay/stream");
  es.onmessage = (e) => onMessage(JSON.parse(e.data));
  return () => es.close();
}

/** Text -> speech audio (xAI TTS). Returns an object URL to play. */
export async function speak(text: string): Promise<string> {
  const r = await fetch("/api/tts", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!r.ok) throw new Error(await errorText(r, "/api/tts"));
  return URL.createObjectURL(await r.blob());
}

/** Grab a downscaled JPEG of the current video frame (for the Grok vision fallback). */
export function snapshot(video: HTMLVideoElement, width = 384): string {
  const c = document.createElement("canvas");
  c.width = width;
  c.height = Math.round((video.videoHeight / video.videoWidth) * width) || width;
  c.getContext("2d")!.drawImage(video, 0, 0, c.width, c.height);
  return c.toDataURL("image/jpeg", 0.7);
}
