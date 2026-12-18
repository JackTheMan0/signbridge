// Plays a sequence of sign tokens for the signer, with big captions the room can read.
// Each gloss plays /public/signs/<GLOSS>.mp4. A token without a clip, or whose clip fails to load,
// is fingerspelled: /public/signs/letters/<L>.png when that image exists, the plain letter otherwise.
// Two <video> elements take turns (token index % 2), so the next clip is already loaded when the
// current one ends and there is no black frame between signs.
// Layout: the clip area (.screen) on top, the caption bar below it, so captions never cover the hands
// whatever the clip's aspect ratio.
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { SignToken } from "../lib/api";

const LETTER_MS = 450; // per letter in words of up to 4 letters
const LETTER_MS_LONG = 350; // per letter in longer words
const DOUBLE_GAP_MS = 150; // blank hand between two identical letters (COFFEE's FF), so the repeat shows
const CLIP_TIMEOUT_MS = 8000; // a clip that never loads or never ends must not stall the sentence

export type Speaker = "caller" | "signer" | "idle";

const SPEAKER_LABEL: Record<Speaker, string> = {
  caller: "Caller speaking",
  signer: "Signer signing",
  idle: "Waiting for the caller",
};

const clipUrl = (gloss: string) => `/signs/${encodeURIComponent(gloss)}.mp4`;
const lettersOf = (gloss: string) => gloss.replace(/[^A-Z]/gi, "").toUpperCase().split("");
// Glosses that have a clip, from /api/health `clips`, fetched once. A token whose gloss has no clip is
// fingerspelled at once instead of waiting for a 404. Until health answers, or if it fails or has no
// `clips`, every sign token tries its clip and a failed load falls back to fingerspelling as before.
let clipList: ReadonlySet<string> | undefined;
let clipsReady: Promise<unknown> | undefined;
const loadClipList = () =>
  (clipsReady ??= fetch("/api/health")
    .then((r) => (r.ok ? r.json() : undefined))
    .then((d) => {
      if (Array.isArray(d?.clips)) clipList = new Set(d.clips.map((g: unknown) => String(g).toUpperCase()));
    })
    .catch(() => {}));

const letterUrl = (letter: string) => `/signs/letters/${letter}.png`;
// Letter PNGs that loaded or 404'd, so each is requested once and the plain letter shows meanwhile.
const letterImages = new Map<string, boolean>();
// All 26 are fetched and decoded once, when the first player mounts, so a letter's first use already
// shows its hand image. Without the letters folder they all end up `false` and plain letters show.
let lettersReady: Promise<unknown> | undefined;
const preloadLetters = () =>
  (lettersReady ??= Promise.all(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("").map((letter) => {
      const img = new Image();
      img.src = letterUrl(letter);
      return img.decode().then(
        () => letterImages.set(letter, true),
        () => letterImages.set(letter, false),
      );
    }),
  ));

interface Props {
  tokens: SignToken[];
  /** The caller's words in English, shown under the signs. */
  sentence?: string;
  /** Who is talking right now. Without it the badge says "Caller" while signs play. */
  speaker?: Speaker;
  onFinished?: () => void; // called once each time a sentence has finished playing
}

export function SignPlayer({ tokens, sentence, speaker, onFinished }: Props) {
  const [i, setI] = useState(0); // current token
  // Current letter while fingerspelling, tagged with its token so a letter index from the previous
  // token (or the previous run, on Replay) never paints for a frame before the effect resets it.
  const [spell, setSpell] = useState<{ at: number; k: number; gap?: boolean }>({ at: -1, k: 0 });
  const [failed, setFailed] = useState<ReadonlySet<string>>(() => new Set()); // glosses whose clip won't load
  const [, rerender] = useState(0);
  useEffect(() => {
    let live = true;
    preloadLetters().then(() => live && rerender((x) => x + 1));
    loadClipList().then(() => live && rerender((x) => x + 1));
    return () => {
      live = false;
    };
  }, []);
  // Gloss whose first frame each slot has decoded. A slot becomes visible only then, so a clip that is
  // still loading never shows as a black frame: the player keeps its previous look until the frame is there.
  const [loaded, setLoaded] = useState<readonly (string | undefined)[]>([undefined, undefined]);
  const markLoaded = (s: number, gloss: string | undefined) =>
    setLoaded((l) => (l[s] === gloss ? l : l.map((g, n) => (n === s ? gloss : g))));
  const video0 = useRef<HTMLVideoElement>(null);
  const video1 = useRef<HTMLVideoElement>(null);
  const root = useRef<HTMLDivElement>(null);
  const [full, setFull] = useState(false);
  const buttonClickAt = useRef(-1e9); // a double-click that starts on Replay or ⛶ is not a fullscreen toggle
  const canFull = typeof document !== "undefined" && document.fullscreenEnabled;

  // Fullscreen for the room: the ⛶ button or a double-click on the clip area toggles it; Esc exits.
  useEffect(() => {
    const sync = () => setFull(!!root.current && document.fullscreenElement === root.current);
    document.addEventListener("fullscreenchange", sync);
    return () => document.removeEventListener("fullscreenchange", sync);
  }, []);
  const toggleFull = () => {
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    else root.current?.requestFullscreen().catch(() => {});
  };
  const videos = [video0, video1];

  // New sentence: start from the top in the same render, so no effect runs on a stale index.
  const [shown, setShown] = useState(tokens);
  if (shown !== tokens) {
    setShown(tokens);
    setI(0);
    setSpell({ at: -1, k: 0 });
  }

  const isClip = (t: SignToken | undefined) =>
    !!t && !t.fingerspell && !failed.has(t.gloss) && (!clipList || clipList.has(t.gloss.toUpperCase()));
  const tok = tokens[i];
  const playingClip = isClip(tok);
  const k = spell.at === i ? spell.k : 0;
  const gap = spell.at === i && !!spell.gap; // the blank between two identical letters
  const finished = tokens.length > 0 && i >= tokens.length;
  // The token on screen: the current one, or the last one held when the sentence has finished,
  // so the player shows the final frame or letter instead of going black.
  const shownIdx = finished ? tokens.length - 1 : i;
  const shownClip = isClip(tokens[shownIdx]);
  const advanceFrom = (j: number) => setI((n) => (n === j ? n + 1 : n));
  const onFinishedRef = useRef(onFinished);
  onFinishedRef.current = onFinished;
  useEffect(() => {
    if (finished) onFinishedRef.current?.();
  }, [finished, tokens]);

  // Slot s holds the first clip at or after the current token whose index has parity s:
  // the clip playing now in one slot, the next clip preloading in the other.
  const slotGloss = (s: number) => {
    for (let j = shownIdx; j < tokens.length; j++) if (j % 2 === s && isClip(tokens[j])) return tokens[j].gloss;
    return undefined;
  };

  const glosses = [slotGloss(0), slotGloss(1)];
  const onSlot = shownClip ? shownIdx % 2 : -1;

  // Before paint, after every render: a slot whose gloss changed (or went away) is no longer "loaded",
  // even when the browser fires no `emptied` (removing src doesn't), so it can't show at readyState 0.
  // A slot that isn't on screen is paused and rewound while hidden, so it never shows an old frame or
  // keeps playing in the background.
  const slotWas = useRef<(string | undefined)[]>([undefined, undefined]);
  useLayoutEffect(() => {
    videos.forEach((ref, s) => {
      const v = ref.current;
      if (slotWas.current[s] !== glosses[s]) {
        slotWas.current[s] = glosses[s];
        markLoaded(s, undefined);
      }
      if (!v || s === onSlot) return;
      if (!v.paused) v.pause();
      if (glosses[s] && v.currentTime !== 0) v.currentTime = 0;
    });
  });

  // Play the current clip. The timeout moves on if it never ends.
  useEffect(() => {
    if (!playingClip) return;
    const v = videos[i % 2].current;
    if (v) {
      if (v.currentTime !== 0) v.currentTime = 0; // a preloaded clip is already at 0; seeking it would drop its frame
      v.play().catch(() => {}); // muted autoplay is allowed; a load error is handled by onError
    }
    const id = window.setTimeout(() => advanceFrom(i), CLIP_TIMEOUT_MS);
    return () => window.clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [i, tokens, playingClip]);

  // Fingerspell the current token one letter at a time.
  useEffect(() => {
    if (!tok || playingClip) return;
    const ls = lettersOf(tok.gloss);
    if (ls.length === 0) return advanceFrom(i);
    const ms = ls.length <= 4 ? LETTER_MS : LETTER_MS_LONG;
    let id = 0;
    const show = (step: number) => {
      setSpell({ at: i, k: step });
      id = window.setTimeout(() => {
        if (step + 1 >= ls.length) return advanceFrom(i);
        if (ls[step + 1] !== ls[step]) return show(step + 1);
        setSpell({ at: i, k: step, gap: true });
        id = window.setTimeout(() => show(step + 1), DOUBLE_GAP_MS);
      }, ms);
    };
    show(0);
    return () => window.clearTimeout(id);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [i, tokens, playingClip]);

  const who: Speaker = speaker ?? (tok ? "caller" : "idle");
  const letters = tok && !playingClip ? lettersOf(tok.gloss) : [];
  const shownLetters = tokens[shownIdx] && !shownClip ? lettersOf(tokens[shownIdx].gloss) : [];
  const shownK = finished ? shownLetters.length - 1 : Math.min(k, shownLetters.length - 1);
  const letter = shownLetters[shownK];

  return (
    <div className={`sign-player ${who}`} ref={root}>
      <div
        className="screen"
        onMouseDown={(e) => e.detail > 1 && e.preventDefault()} // no text selection on double-click
        onClickCapture={(e) => {
          if ((e.target as HTMLElement).closest("button")) buttonClickAt.current = e.timeStamp;
        }}
        onDoubleClick={(e) => canFull && e.timeStamp - buttonClickAt.current > 600 && toggleFull()}
      >
        {videos.map((ref, s) => {
          const gloss = glosses[s];
          return (
            <video
              key={s}
              ref={ref}
              className={shownClip && shownIdx % 2 === s && gloss && loaded[s] === gloss ? "on" : undefined}
              src={gloss ? clipUrl(gloss) : undefined}
              data-gloss={gloss}
              preload="auto"
              muted
              playsInline
              onLoadedData={(e) => e.currentTarget.readyState >= 2 && markLoaded(s, e.currentTarget.dataset.gloss)}
              onEmptied={() => markLoaded(s, undefined)}
              onEnded={() => playingClip && i % 2 === s && advanceFrom(i)}
              onError={(e) => {
                const g = e.currentTarget.dataset.gloss;
                if (g) setFailed((f) => new Set(f).add(g)); // fingerspell it instead
              }}
            />
          );
        })}

        {letter && !gap && (
          <div className="hand" key={`${shownIdx}-${shownK}`}>
            {letterImages.get(letter) ? <div className="letter-tag">{letter}</div> : <div className="letter">{letter}</div>}
            {letterImages.get(letter) !== false && (
              <img
                src={letterUrl(letter)}
                alt={`Fingerspelled letter ${letter}`}
                hidden={!letterImages.get(letter)}
                onLoad={() => {
                  if (!letterImages.get(letter)) rerender((x) => x + 1);
                  letterImages.set(letter, true);
                }}
                onError={() => letterImages.set(letter, false)}
              />
            )}
          </div>
        )}

        {!tokens.length && <div className="idle-text">Waiting for speech…</div>}

        <div className="plate" aria-hidden="true">
          <span className="avatar">
            <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z" />
            </svg>
          </span>
          Hearing caller · English
        </div>
        <div className={`speaker ${who}`} role="status">
          <span className="dot" />
          {SPEAKER_LABEL[who]}
        </div>

        {finished && (
          <button
            className="replay"
            type="button"
            onClick={() => {
              setI(0);
              setSpell({ at: -1, k: 0 });
            }}
          >
            ↻ Replay
          </button>
        )}

        {canFull && (
          <button
            className="fullscreen"
            type="button"
            onClick={toggleFull}
            aria-label={full ? "Exit fullscreen" : "Fullscreen"}
            title={full ? "Exit fullscreen (Esc)" : "Fullscreen (or double-click)"}
          >
            ⛶
          </button>
        )}
      </div>

      {/* Always present, so the clip area keeps its size when the first sentence arrives. */}
      <div className="captions" aria-live="polite">
        <div className={finished ? "now all" : "now"}>
          {finished && (sentence ?? tokens.map((t) => t.gloss.replace(/-/g, " ")).join(" "))}
          {tok && playingClip && tok.gloss.replace(/-/g, " ")}
          {tok &&
            !playingClip &&
            letters.map((l, n) => (
              <span key={n} className={n === k ? "cur" : undefined}>
                {l}
              </span>
            ))}
        </div>
        {sentence && !finished && <div className="said">“{sentence}”</div>}
        <div className="strip">
          {tokens.map((t, n) => (
            <span key={n} className={[n === i ? "cur" : "", isClip(t) ? "" : "spelled"].join(" ").trim() || undefined}>
              {t.gloss}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}
