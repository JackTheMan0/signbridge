// Splits the continuous landmark stream into one clip per sign.
// Heuristic: a sign starts when a hand appears and moves; it ends after the hands
// have been still or out of frame for `restMs`.
// A grid over the public café clips (rest 250–800 ms, motion 0.002–0.012) kept
// restMs 450 and motionThreshold 0.004: those values cut one clip from each sign
// that MediaPipe could see as a single motion.
import type { Frame } from "./landmarks";

export interface SegmenterOptions {
  restMs?: number; // stillness that ends a sign
  minFrames?: number; // ignore blips shorter than this
  motionThreshold?: number; // wrist movement per frame (image-normalised units)
}

export class SignSegmenter {
  private buf: Frame[] = [];
  private lastMotion = 0;
  private prev: Frame | null = null;
  private opts: Required<SegmenterOptions>;

  constructor(private onClip: (frames: Frame[]) => void, opts: SegmenterOptions = {}) {
    this.opts = { restMs: 450, minFrames: 8, motionThreshold: 0.004, ...opts };
  }

  push(f: Frame) {
    const hasHands = !!(f.left || f.right);
    const moving = hasHands && this.prev ? wristDelta(this.prev, f) > this.opts.motionThreshold : false;
    this.prev = f;

    if (moving) this.lastMotion = f.t;
    if (hasHands && (moving || this.buf.length)) this.buf.push(f);

    const resting = f.t - this.lastMotion > this.opts.restMs;
    if (this.buf.length && (resting || !hasHands)) {
      if (this.buf.length >= this.opts.minFrames) this.onClip(this.buf);
      this.buf = [];
    }
  }
}

function wristDelta(a: Frame, b: Frame): number {
  let d = 0;
  for (const side of ["left", "right"] as const) {
    const pa = a[side]?.[0];
    const pb = b[side]?.[0];
    if (pa && pb) d = Math.max(d, Math.hypot(pa[0] - pb[0], pa[1] - pb[1]));
  }
  return d;
}
