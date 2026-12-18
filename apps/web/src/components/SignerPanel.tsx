// Sign -> Speech. Your tile: webcam, landmark overlay, and a subtitle bar that shows the glosses
// as they are read, then the English sentence sent to the caller.
// "Teach a sign" saves labelled examples to the server so the recogniser learns new signs.
import { useEffect, useRef, useState } from "react";
import { LandmarkTracker, type Frame } from "../lib/landmarks";
import { SignSegmenter } from "../lib/segmenter";
import { addTemplate, getVocabulary, recogniseSign, sendGlosses, snapshot, speak } from "../lib/api";

const SENTENCE_PAUSE_MS = 1800; // no new sign for this long = sentence finished

export function SignerPanel() {
  const video = useRef<HTMLVideoElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [ready, setReady] = useState(false);
  const [status, setStatus] = useState("Starting the camera…");
  const [glosses, setGlosses] = useState<string[]>([]); // the sentence being signed now
  const [sentence, setSentence] = useState(""); // the last sentence sent to the caller
  const [vocabulary, setVocabulary] = useState<string[]>();
  const [handsInView, setHandsInView] = useState(false);
  const [teachLabel, setTeachLabel] = useState("");
  const [teachOpen, setTeachOpen] = useState(true); // open as soon as capture controls are shown
  const teachRef = useRef(teachLabel);
  teachRef.current = teachLabel;
  const [speakLocally, setSpeakLocally] = useState(true);
  const speakLocallyRef = useRef(speakLocally);
  speakLocallyRef.current = speakLocally;
  const keyframes = useRef<string[]>([]);
  const glossBuf = useRef<string[]>([]);
  const flushTimer = useRef<number | undefined>(undefined);

  const refreshVocabulary = () =>
    getVocabulary()
      .then(setVocabulary)
      .catch(() => setVocabulary(undefined));

  useEffect(() => {
    refreshVocabulary();
  }, []);

  useEffect(() => {
    let stop = false;
    let hands = false;
    const tracker = new LandmarkTracker();

    const finishSentence = async () => {
      const words = glossBuf.current;
      glossBuf.current = [];
      if (!words.length) return;
      // The server writes the sentence; the call agent speaks it to the caller.
      setStatus("Writing the sentence…");
      let text: string;
      try {
        const sent = await sendGlosses(words);
        text = sent.text;
        setSentence(text);
        setGlosses((g) => g.slice(words.length));
        setStatus(sent.source === "grok" ? "Sent to the caller" : "Sent to the caller, worded by the phrasebook (Grok is off)");
      } catch (e) {
        setStatus(`Couldn't send that to the caller: ${e instanceof Error ? e.message : e}`);
        return;
      }
      if (!speakLocallyRef.current) return;
      try {
        await new Audio(await speak(text)).play();
      } catch {
        setStatus("Sent to the caller. Reading it aloud here needs Grok, which is off.");
      }
    };

    const segmenter = new SignSegmenter(async (frames: Frame[]) => {
      const label = teachRef.current.trim().toUpperCase();
      const shots = keyframes.current.slice(-4);
      keyframes.current = [];
      if (label) {
        try {
          const { count } = await addTemplate(label, frames);
          setStatus(`Saved example ${count} of ${label}. Sign it again, or clear the name to go back to reading signs.`);
          refreshVocabulary();
        } catch (e) {
          setStatus(`Couldn't save that example: ${e instanceof Error ? e.message : e}`);
        }
        return;
      }
      const r = await recogniseSign(frames, shots);
      if (r.source === "rest") return; // resting hands: not a sign, nothing to say
      if (!r.gloss) return setStatus("Didn't catch that sign. Try it again, a little slower.");
      setStatus(`Read ${r.gloss}, ${(r.confidence * 100).toFixed(0)}% sure`);
      if (!glossBuf.current.length) setSentence("");
      glossBuf.current.push(r.gloss);
      setGlosses((g) => [...g.slice(-12), r.gloss!]);
      window.clearTimeout(flushTimer.current);
      flushTimer.current = window.setTimeout(finishSentence, SENTENCE_PAUSE_MS);
    });

    (async () => {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
      video.current!.srcObject = stream;
      await video.current!.play();
      setStatus("Loading hand tracking…");
      await tracker.init();
      setReady(true);
      setStatus("");
      let lastShot = 0;
      const loop = () => {
        if (stop) return;
        const t = performance.now();
        const f = tracker.detect(video.current!, t);
        draw(canvas.current!, video.current!, f);
        const seen = Boolean(f.left || f.right);
        if (seen !== hands) setHandsInView((hands = seen));
        if (seen && t - lastShot > 250) {
          keyframes.current.push(snapshot(video.current!));
          keyframes.current = keyframes.current.slice(-8);
          lastShot = t;
        }
        segmenter.push(f);
        requestAnimationFrame(loop);
      };
      loop();
    })().catch((e) =>
      setStatus(
        e?.name === "NotAllowedError"
          ? "The camera is blocked. Allow it from the camera icon in the address bar, then reload."
          : `The camera didn't start: ${e?.message ?? e}`,
      ),
    );

    return () => {
      stop = true;
      window.clearTimeout(flushTimer.current);
      (video.current?.srcObject as MediaStream | null)?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  const teaching = teachLabel.trim().toUpperCase();
  const untaught = vocabulary !== undefined && vocabulary.length === 0;
  const hint = !ready
    ? status
    : teaching
      ? `Sign ${teaching} once, then rest your hands.`
      : untaught
        ? "No signs taught yet. Open Teach a sign below."
        : "Sign to the camera. Rest your hands to finish a sentence.";
  // The quiet line under the subtitle. Before the camera is ready, the hint above already says it.
  const detail = ready ? status : "";

  return (
    <section className="tile signer-tile" aria-label="The signer's camera">
      <div className={handsInView ? "camera hands" : "camera"}>
        <div className="stage">
          <video
            ref={video}
            muted
            playsInline
            className="mirror"
            onLoadedMetadata={(e) => {
              // Size the camera box to the webcam's real shape, so nothing is cropped (styles.css).
              const v = e.currentTarget;
              if (v.videoWidth && v.videoHeight)
                document.documentElement.style.setProperty("--cam-ratio", String(v.videoWidth / v.videoHeight));
            }}
          />
          <canvas ref={canvas} className="overlay mirror" />
          <div className={teaching ? "name-tag teaching" : "name-tag"}>
            <span className="dot" aria-hidden="true" />
            {teaching ? `Teaching ${teaching}` : "Deaf signer · ASL"}
            <span className="sr-only">{handsInView ? ", hands in view" : ", no hands in view"}</span>
          </div>
        </div>
        <div className="subtitles" aria-live="polite">
          {sentence ? (
            <p className="said">{sentence}</p>
          ) : glosses.length ? (
            <p className="signs">
              {glosses.map((g, n) => (
                <span key={n} className={n === glosses.length - 1 ? "cur" : undefined}>
                  {g}
                </span>
              ))}
            </p>
          ) : (
            <p className="hint">{hint}</p>
          )}
          <p className="detail">{sentence && glosses.length ? glosses.join(" ") : detail}</p>
        </div>
      </div>
      <details className="teach" open={teachOpen} onToggle={(e) => setTeachOpen((e.currentTarget as HTMLDetailsElement).open)}>
        <summary>
          Teach a sign
          {vocabulary !== undefined && (
            <span className="known">
              {vocabulary.length === 1 ? "1 sign known" : `${vocabulary.length} signs known`}
            </span>
          )}
        </summary>
        <label className="field">
          Sign name
          <input
            value={teachLabel}
            onChange={(e) => setTeachLabel(e.target.value)}
            placeholder="HELLO"
            autoComplete="off"
            spellCheck={false}
          />
        </label>
        <p className="help">
          While a name is set, every sign you make is saved as an example of it. Three to five examples per sign
          work best. Clear the name to go back to reading signs.
        </p>
        <label className="check">
          <input type="checkbox" checked={speakLocally} onChange={(e) => setSpeakLocally(e.target.checked)} />
          Also read my sentences aloud on this device
        </label>
      </details>
    </section>
  );
}

// MediaPipe's 21 hand landmarks: 0 is the wrist, then four joints per finger from thumb (1-4) to
// little finger (17-20). Each finger is drawn as a chain from the palm out, and the palm closes the
// knuckles (5, 9, 13, 17) back to the wrist.
const FINGERS: readonly (readonly number[])[] = [
  [0, 1, 2, 3, 4],
  [5, 6, 7, 8],
  [9, 10, 11, 12],
  [13, 14, 15, 16],
  [17, 18, 19, 20],
];
const PALM = [0, 5, 9, 13, 17, 0] as const;
const TIPS = new Set([4, 8, 12, 16, 20]);
// The signer's colour from the page theme (--signer), read once. Fallback if the variable is missing.
let signerColour: string | undefined;
const signer = (el: Element) =>
  (signerColour ??= getComputedStyle(el).getPropertyValue("--signer").trim() || "#16a34a");

function draw(c: HTMLCanvasElement, v: HTMLVideoElement, f: Frame) {
  // Resizing a canvas clears and reallocates it, so only do it when the camera size changes.
  if (c.width !== v.videoWidth || c.height !== v.videoHeight) {
    c.width = v.videoWidth;
    c.height = v.videoHeight;
  }
  const g = c.getContext("2d")!;
  g.clearRect(0, 0, c.width, c.height);
  const green = signer(c);
  const unit = c.width / 640; // line weights are tuned for the 640 px camera feed
  for (const hand of [f.left, f.right]) {
    if (!hand) continue;
    const at = (i: number): [number, number] => [hand[i][0] * c.width, hand[i][1] * c.height];
    const path = (chain: readonly number[]) => {
      g.beginPath();
      chain.forEach((i, n) => (n ? g.lineTo(...at(i)) : g.moveTo(...at(i))));
    };
    g.lineCap = "round";
    g.lineJoin = "round";

    // The palm: a light tinted shape, so the hand reads as one object rather than loose sticks.
    path(PALM);
    g.globalAlpha = 0.18;
    g.fillStyle = green;
    g.fill();
    g.globalAlpha = 1;

    // Every bone twice: a soft white outline first, then the green line on top. That keeps the
    // skeleton visible on dark sleeves and bright walls alike.
    const bones = [PALM, ...FINGERS];
    g.strokeStyle = "rgba(255, 255, 255, 0.85)";
    g.lineWidth = 6.5 * unit;
    for (const chain of bones) {
      path(chain);
      g.stroke();
    }
    g.strokeStyle = green;
    g.lineWidth = 3.5 * unit;
    for (const chain of bones) {
      path(chain);
      g.stroke();
    }

    // The joints: white dots ringed in green, filled green and a little larger at the fingertips.
    g.lineWidth = 2 * unit;
    for (let i = 0; i < hand.length; i++) {
      const [x, y] = at(i);
      g.beginPath();
      g.arc(x, y, (TIPS.has(i) ? 5 : 3.5) * unit, 0, Math.PI * 2);
      g.fillStyle = TIPS.has(i) ? green : "#ffffff";
      g.fill();
      g.strokeStyle = TIPS.has(i) ? "#ffffff" : green;
      g.stroke();
    }
  }
}
