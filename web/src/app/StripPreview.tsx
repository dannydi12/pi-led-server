import { useEffect, useEffectEvent, useRef, useState } from "react";

/** How long to wait before reconnecting after the preview socket closes (a restart, a phone waking). */
const RECONNECT_MILLISECONDS = 2000;

interface Rgb {
  red: number;
  green: number;
  blue: number;
}

type Connection = "connecting" | "live" | "offline";

/** The strip as it is right now, drawn from the server's live preview of every frame. */
export function StripPreview() {
  const stripCanvas = useRef<HTMLCanvasElement>(null);
  const spillCanvas = useRef<HTMLCanvasElement>(null);
  const connection = usePreviewFrames((pixels) => {
    const colors = screenColors(pixels);
    if (stripCanvas.current !== null) {
      drawStrip(stripCanvas.current, colors);
    }
    if (spillCanvas.current !== null) {
      drawSpill(spillCanvas.current, colors);
    }
  });

  return (
    <div className="relative">
      {/* The strip's light spilling onto the wall behind it: the frame stretched and blurred. */}
      <canvas
        ref={spillCanvas}
        aria-hidden
        className="pointer-events-none absolute inset-x-0 -top-10 h-40 w-full opacity-70 blur-2xl"
      />
      <div className="relative h-16 sm:h-20">
        <div className="absolute inset-x-0 top-1/2 h-3 -translate-y-1/2 rounded-full bg-panel-raised ring-1 ring-line" />
        <canvas
          ref={stripCanvas}
          role="img"
          aria-label="Live view of the LED strip"
          className="absolute inset-0 size-full"
        />
        {connection !== "live" && (
          <p className="absolute inset-0 flex items-center justify-center text-xs text-ink-muted">
            {connection === "connecting" ? "Connecting to the strip…" : "Lost the strip. Reconnecting…"}
          </p>
        )}
      </div>
    </div>
  );
}

/** Calls `onFrame` with each frame the server sends: one red, green, blue byte triple per LED. */
function usePreviewFrames(onFrame: (pixels: Uint8Array) => void): Connection {
  const [connection, setConnection] = useState<Connection>("connecting");
  const handleFrame = useEffectEvent(onFrame);

  useEffect(() => {
    let socket: WebSocket | undefined;
    let reconnectTimer: number | undefined;
    let closed = false;

    function connect() {
      const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
      socket = new WebSocket(`${protocol}//${window.location.host}/api/live/preview`);
      socket.binaryType = "arraybuffer";
      socket.onopen = () => {
        setConnection("live");
      };
      socket.onmessage = (event: MessageEvent<unknown>) => {
        if (event.data instanceof ArrayBuffer) {
          handleFrame(new Uint8Array(event.data));
        }
      };
      socket.onclose = () => {
        if (closed) {
          return;
        }
        setConnection("offline");
        reconnectTimer = window.setTimeout(connect, RECONNECT_MILLISECONDS);
      };
    }

    connect();
    return () => {
      closed = true;
      window.clearTimeout(reconnectTimer);
      socket?.close();
    };
  }, []);

  return connection;
}

/**
 * The preview's bytes are what the strip receives: brightness and gamma are already applied, so a
 * byte is how long the LED is lit, which is linear in light. A screen expects gamma-encoded values,
 * so each byte is raised to 1 / 2.2 (the server's gamma) to look on screen as the LED looks in the room.
 */
function screenLevel(duty: number): number {
  return Math.round(255 * (duty / 255) ** (1 / 2.2));
}

/** Each LED's colour at screen brightness, from bytes that come in red, green, blue triples. */
function screenColors(pixels: Uint8Array): Rgb[] {
  const colors: Rgb[] = [];
  let red = 0;
  let green = 0;
  for (const [index, duty] of pixels.entries()) {
    const level = screenLevel(duty);
    if (index % 3 === 0) {
      red = level;
    } else if (index % 3 === 1) {
      green = level;
    } else {
      colors.push({ red, green, blue: level });
    }
  }
  return colors;
}

/** Fits the canvas's pixels to its size on screen, so the LEDs stay sharp on high-density displays. */
function fitToScreen(canvas: HTMLCanvasElement): CanvasRenderingContext2D | null {
  const scale = window.devicePixelRatio;
  const width = Math.round(canvas.clientWidth * scale);
  const height = Math.round(canvas.clientHeight * scale);
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
  return canvas.getContext("2d");
}

/** Each LED as a bright core with a soft halo, the halos adding up where neighbours overlap. */
function drawStrip(canvas: HTMLCanvasElement, colors: Rgb[]) {
  const context = fitToScreen(canvas);
  if (context === null) {
    return;
  }
  const { width, height } = canvas;
  const pitch = width / colors.length;
  const middle = height / 2;
  const coreSize = Math.max(Math.min(pitch * 0.55, height * 0.16), 1.5);
  const haloRadius = Math.max(pitch * 2.5, height * 0.4);
  // Many halos overlap at each point, so each is faint enough that together they glow without
  // washing out the cores.
  const haloOpacity = Math.min(0.35, (1.5 * pitch) / haloRadius);

  context.clearRect(0, 0, width, height);
  context.globalCompositeOperation = "lighter";
  for (const [led, { red, green, blue }] of colors.entries()) {
    if (red + green + blue === 0) {
      continue;
    }
    const center = (led + 0.5) * pitch;
    const halo = context.createRadialGradient(center, middle, 0, center, middle, haloRadius);
    halo.addColorStop(0, `rgb(${String(red)} ${String(green)} ${String(blue)} / ${String(haloOpacity)})`);
    halo.addColorStop(1, `rgb(${String(red)} ${String(green)} ${String(blue)} / 0)`);
    context.fillStyle = halo;
    context.fillRect(center - haloRadius, middle - haloRadius, haloRadius * 2, haloRadius * 2);

    context.fillStyle = `rgb(${String(red)} ${String(green)} ${String(blue)})`;
    context.fillRect(center - coreSize / 2, middle - coreSize / 2, coreSize, coreSize);
  }
}

/** The frame one pixel high, which CSS stretches and blurs into the light on the wall. */
function drawSpill(canvas: HTMLCanvasElement, colors: Rgb[]) {
  const image = new ImageData(colors.length, 1);
  for (const [led, { red, green, blue }] of colors.entries()) {
    image.data.set([red, green, blue, 255], led * 4);
  }
  if (canvas.width !== image.width || canvas.height !== 1) {
    canvas.width = image.width;
    canvas.height = 1;
  }
  canvas.getContext("2d")?.putImageData(image, 0, 0);
}
