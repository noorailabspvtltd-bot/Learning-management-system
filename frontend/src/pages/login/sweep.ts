// The liquid edge of the login panel. Each row of the edge moves with its own small delay,
// so the edge bends like a wave while it travels across the card.
const ROWS = Array.from({ length: 49 }, (_, i) => i / 48);
const FRAMES = 30;
const WAVE = 0.45; // How far behind the slowest row is.

type Edge = (y: number) => number; // Edge position in % of the card width, for y from 0 to 1.

const closed: Edge = () => 0;
const full: Edge = () => 100;
/** The panel at rest: a round shape on the left half of the card. */
const rest: Edge = (y) => 49 * Math.sqrt(Math.max(0, 1 - ((y - 0.32) / 0.6) ** 2));

/** Shows the area between one side of the box and the edge. */
function toPolygon(edge: Edge, side: "0%" | "100%" = "0%"): string {
  const points = ROWS.map((y) => `${edge(y).toFixed(2)}% ${(y * 100).toFixed(2)}%`);
  return `polygon(${side} 0%, ${points.join(", ")}, ${side} 100%)`;
}

export const REST_CLIP = toPolygon(rest);

const ease = (t: number) => (t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2);

function sweepFrames(from: Edge, to: Edge, side?: "0%" | "100%"): Keyframe[] {
  const phase = Math.random() * Math.PI * 2; // A slightly different wave each time.
  return Array.from({ length: FRAMES + 1 }, (_, frame) => {
    const time = (frame / FRAMES) * (1 + WAVE);
    return {
      clipPath: toPolygon((y) => {
        const delay = ((Math.sin(phase + y * 4) + 1) / 2) * WAVE;
        const progress = ease(Math.min(1, Math.max(0, time - delay)));
        return from(y) + (to(y) - from(y)) * progress;
      }, side),
    };
  });
}

function canAnimate(panel: HTMLElement) {
  return (
    typeof panel.animate === "function" &&
    !document.hidden &&
    !window.matchMedia("(prefers-reduced-motion: reduce)").matches
  );
}

const isWide = () => window.matchMedia("(min-width: 768px)").matches;

/** Page load: the panel flows in from the left. Small screens have no panel at rest. */
export function sweepIn(panel: HTMLElement): Animation | null {
  if (!canAnimate(panel) || !isWide()) return null;
  return panel.animate(sweepFrames(closed, rest), { duration: 900 });
}

/**
 * After a successful login: the panel covers the card, and the card melts into the page background.
 * Then a cover with that same background is ready for the portal to open under it.
 * Resolves when it is time to open the portal.
 */
export async function sweepOut(card: HTMLElement, panel: HTMLElement): Promise<void> {
  if (!canAnimate(panel)) return;
  const frames = sweepFrames(isWide() ? rest : closed, full);
  await panel.animate(frames, { duration: 650, fill: "forwards" }).finished.catch(() => {});
  card.style.background = "transparent"; // The panel covers it now; avoids a white outline while fading.
  await card
    .animate([{ opacity: 1 }, { opacity: 0, transform: "scale(1.04)" }], {
      duration: 220,
      easing: "ease-in",
      fill: "forwards",
    })
    .finished.catch(() => {});
  void revealPortal();
}

/** The cover flows off to the right while the portal settles into place. It outlives the login page. */
async function revealPortal() {
  const cover = document.createElement("div");
  cover.className = "signin-cover";
  cover.setAttribute("aria-hidden", "true");
  document.body.append(cover);
  // Two frames: the portal is rendered under the cover before it starts to move.
  await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  document.getElementById("root")?.animate(
    [{ opacity: 0.4, transform: "scale(0.97)", transformOrigin: "50% 40vh" }, { transformOrigin: "50% 40vh" }],
    { duration: 1000, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" },
  );
  await cover
    .animate(sweepFrames(closed, full, "100%"), { duration: 950, fill: "forwards" })
    .finished.catch(() => {});
  cover.remove();
}
