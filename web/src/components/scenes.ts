import type { Effect, Preset, Scene } from "../api/client";

/**
 * Whether two scenes from the server show the same thing. The server writes every scene out with
 * all its settings in the effect's own order, so equal scenes serialise identically.
 */
export function isSameScene(first: Scene, second: Scene): boolean {
  return first.effect === second.effect && JSON.stringify(first.params) === JSON.stringify(second.params);
}

/** The preset whose scene this is, if any. */
export function presetShowing(presets: readonly Preset[], scene: Scene): Preset | undefined {
  return presets.find((preset) => isSameScene(preset.scene, scene));
}

/** The effect a scene uses, which the server guarantees is one it lists. */
export function effectOf(effects: readonly Effect[], scene: Scene): Effect {
  const effect = effects.find((candidate) => candidate.id === scene.effect);
  if (effect === undefined) {
    throw new Error(`The server listed no effect called ${scene.effect}.`);
  }
  return effect;
}
