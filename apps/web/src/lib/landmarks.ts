// Webcam -> MediaPipe hand, pose, face mesh, and brow blendshapes, entirely in the browser.
// Only landmarks (a few KB/s) go to the server, never raw video, unless we
// fall back to Grok vision for an unknown sign (see api.ts: signToText).
import {
  FaceLandmarker,
  FilesetResolver,
  HandLandmarker,
  PoseLandmarker,
  type Category,
  type NormalizedLandmark,
} from "@mediapipe/tasks-vision";

export type Point = [number, number, number];

/** Brow blendshapes used as question cues. Weights are 0..1. Not part of the hand feature vector. */
export interface Brows {
  innerUp: number;
  outerUpLeft: number;
  outerUpRight: number;
  downLeft: number;
  downRight: number;
}

export interface Frame {
  t: number; // ms
  left: Point[] | null;
  right: Point[] | null;
  pose: [number, number, number, number][] | null;
  face: Point[] | null; // face mesh; the ASL model uses the first 468 points
  brows: Brows | null;
}

const WASM = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.35/wasm";
const HAND_MODEL =
  "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";
const POSE_MODEL =
  "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task";
const FACE_MODEL =
  "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task";

const BROW_CATEGORIES = {
  browInnerUp: "innerUp",
  browOuterUpLeft: "outerUpLeft",
  browOuterUpRight: "outerUpRight",
  browDownLeft: "downLeft",
  browDownRight: "downRight",
} as const satisfies Record<string, keyof Brows>;

/** Map a FaceLandmarker blendshape list to the five brow weights. No face -> null. */
export function browsFromCategories(categories: Pick<Category, "categoryName" | "score">[] | undefined): Brows | null {
  if (!categories?.length) return null;
  const score = new Map(categories.map((category) => [category.categoryName, category.score]));
  const brows: Brows = { innerUp: 0, outerUpLeft: 0, outerUpRight: 0, downLeft: 0, downRight: 0 };
  (Object.keys(BROW_CATEGORIES) as (keyof typeof BROW_CATEGORIES)[]).forEach((name) => {
    brows[BROW_CATEGORIES[name]] = score.get(name) ?? 0;
  });
  return brows;
}

export class LandmarkTracker {
  private hands?: HandLandmarker;
  private pose?: PoseLandmarker;
  private face?: FaceLandmarker;

  async init() {
    const vision = await FilesetResolver.forVisionTasks(WASM);
    this.hands = await HandLandmarker.createFromOptions(vision, {
      baseOptions: { modelAssetPath: HAND_MODEL, delegate: "GPU" },
      runningMode: "VIDEO",
      numHands: 2,
    });
    this.pose = await PoseLandmarker.createFromOptions(vision, {
      baseOptions: { modelAssetPath: POSE_MODEL, delegate: "GPU" },
      runningMode: "VIDEO",
      numPoses: 1,
    });
    this.face = await FaceLandmarker.createFromOptions(vision, {
      baseOptions: { modelAssetPath: FACE_MODEL, delegate: "GPU" },
      runningMode: "VIDEO",
      numFaces: 1,
      outputFaceBlendshapes: true,
    });
  }

  detect(video: HTMLVideoElement, t: number): Frame {
    if (!this.hands || !this.pose) throw new Error("LandmarkTracker not initialised");
    const h = this.hands.detectForVideo(video, t);
    const p = this.pose.detectForVideo(video, t);
    const detected = this.face?.detectForVideo(video, t);
    const faceLm = detected?.faceLandmarks[0];
    const frame: Frame = {
      t,
      left: null,
      right: null,
      pose: null,
      face: faceLm ? faceLm.map(toPoint) : null,
      brows: browsFromCategories(detected?.faceBlendshapes[0]?.categories),
    };
    h.landmarks.forEach((lm, i) => {
      // MediaPipe labels handedness from the camera's view; the webcam is mirrored,
      // so "Left" from MediaPipe is the signer's right hand. Keep it consistent with
      // how templates were recorded and it doesn't matter.
      const side = h.handednesses[i]?.[0]?.categoryName === "Left" ? "right" : "left";
      frame[side] = lm.map(toPoint);
    });
    const pl = p.landmarks[0];
    if (pl) frame.pose = pl.map((l) => [l.x, l.y, l.z, l.visibility ?? 1]);
    return frame;
  }
}

const toPoint = (l: NormalizedLandmark): Point => [l.x, l.y, l.z];
