// Thin client for the FastAPI server (apps/server/signbridge/main.py).
// Keep this file and the server routes in sync: it is the contract between the two halves of the team.
import type { Frame } from "./landmarks";

export interface Recognition {
  gloss: string | null;
  confidence: number;
  source: "template" | "grok" | "none";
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

/** Gloss stream (e.g. ["ME", "COFFEE", "WANT"]) -> fluent sentence via Grok. */
export const composeSentence = (glosses: string[], context = "") =>
  post<{ text: string }>("/api/compose", { glosses, context });

/** Spoken/typed sentence -> sign tokens via Grok, constrained to our vocabulary. */
export const textToSign = (text: string) => post<{ tokens: SignToken[] }>("/api/text-to-sign", { text });

/** Send the signer's composed sentence to the call (the Mazed agent picks it up via MCP). */
export const sendToCall = (text: string) => post<{ ok: boolean }>("/api/relay/from-signer", { text });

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
  text: string;
  direction: "to_signer" | "from_signer";
  ts: number;
  payload: { tokens?: SignToken[] };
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
