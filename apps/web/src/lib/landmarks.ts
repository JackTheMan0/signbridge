// Webcam -> MediaPipe hand, pose, and face-mesh landmarks, entirely in the browser.
// Only landmarks (a few KB/s) go to the server, never raw video, unless we
// fall back to Grok vision for an unknown sign (see api.ts: signToText).
import {
  FaceLandmarker,
  FilesetResolver,
  HandLandmarker,
  PoseLandmarker,
  type NormalizedLandmark,
} from "@mediapipe/tasks-vision";

export type Point = [number, number, number];
export interface Frame {
  t: number; // ms
  left: Point[] | null;
  right: Point[] | null;
  pose: [number, number, number, number][] | null;
  face: Point[] | null; // face mesh; the ASL model uses the first 468 points
}

const WASM = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.35/wasm";
const HAND_MODEL =
  "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";
const POSE_MODEL =
  "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task";
const FACE_MODEL =
  "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task";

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
    });
  }

  detect(video: HTMLVideoElement, t: number): Frame {
    if (!this.hands || !this.pose) throw new Error("LandmarkTracker not initialised");
    const h = this.hands.detectForVideo(video, t);
    const p = this.pose.detectForVideo(video, t);
    const faceLm = this.face?.detectForVideo(video, t).faceLandmarks[0];
    const frame: Frame = { t, left: null, right: null, pose: null, face: faceLm ? faceLm.map(toPoint) : null };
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
