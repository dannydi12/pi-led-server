import type { Palette } from "../api/client";

/** A CSS gradient through a palette's colours, back round to the first, since palettes loop. */
export function paletteGradient(colors: readonly string[]): string {
  return `linear-gradient(90deg, ${[...colors, ...colors.slice(0, 1)].join(", ")})`;
}

/** A strip of a palette's colours. */
export function PaletteSwatch({ palette, className }: { palette: Palette; className: string }) {
  return <span className={className} style={{ backgroundImage: paletteGradient(palette.colors) }} />;
}
