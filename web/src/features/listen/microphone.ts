/**
 * Turns this device's microphone into the sound levels the audio effects react to, and streams
 * them to the strip: `BAND_COUNT` bytes per reading, bass first, 0 silent and 255 loud.
 */

/** The server reads exactly this many bands per message and closes the socket on anything else. */
export const BAND_COUNT = 24;

/** The bands are spaced evenly in pitch (logarithmically) between these frequencies. */
const LOWEST_HERTZ = 40;
const HIGHEST_HERTZ = 16_000;

/** About 30 readings a second: smooth on the strip without flooding the Pi's Wi-Fi. */
const SEND_EVERY_MILLISECONDS = 33;

/** 8192 samples at 48 kHz gives 5.9 Hz per bin, so even the narrowest bass band has a bin of its own. */
const FFT_SIZE = 8192;

/** How many decibels below the loudest recent band count as silence. */
const DYNAMIC_RANGE_DECIBELS = 45;

/**
 * The quietest the loudest band is assumed to be, so a silent room reads as silence rather than
 * its background hiss being turned up to full.
 */
const QUIETEST_CEILING_DECIBELS = -55;

/** How fast the automatic gain lets the ceiling fall after something loud, in decibels per reading. */
const CEILING_FALL_PER_READING = 0.15;

/** Stops listening and lets the microphone go. */
export type StopListening = () => void;

/**
 * Starts the microphone and the stream to the strip. `onLevels` gets each reading; `onLost` is
 * called if the connection to the strip drops, after which listening has stopped.
 */
export async function startListening(
  onLevels: (levels: Uint8Array) => void,
  onLost: () => void,
): Promise<StopListening> {
  const stream = await navigator.mediaDevices.getUserMedia({
    // The browser's voice-call processing would flatten music, so take the sound as it is.
    audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false },
  });
  const context = new AudioContext();
  const analyser = context.createAnalyser();
  analyser.fftSize = FFT_SIZE;
  analyser.smoothingTimeConstant = 0.5;
  context.createMediaStreamSource(stream).connect(analyser);

  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const socket = new WebSocket(`${protocol}//${window.location.host}/api/live/audio`);
  const bands = bandBins(context.sampleRate / FFT_SIZE, analyser.frequencyBinCount);
  const spectrum = new Float32Array(analyser.frequencyBinCount);
  let ceiling = QUIETEST_CEILING_DECIBELS;

  const timer = window.setInterval(() => {
    analyser.getFloatFrequencyData(spectrum);
    const decibels = bands.map(({ first, last }) => bandDecibels(spectrum, first, last));
    ceiling = Math.max(ceiling - CEILING_FALL_PER_READING, QUIETEST_CEILING_DECIBELS, ...decibels);
    const floor = ceiling - DYNAMIC_RANGE_DECIBELS;
    const levels = Uint8Array.from(decibels, (level) =>
      Math.round(255 * Math.min(Math.max((level - floor) / DYNAMIC_RANGE_DECIBELS, 0), 1)),
    );
    onLevels(levels);
    if (socket.readyState === WebSocket.OPEN) {
      socket.send(levels);
    }
  }, SEND_EVERY_MILLISECONDS);

  function stop() {
    window.clearInterval(timer);
    socket.onclose = null;
    socket.close();
    for (const track of stream.getTracks()) {
      track.stop();
    }
    void context.close();
  }

  socket.onclose = () => {
    stop();
    onLost();
  };
  return stop;
}

/** The FFT bins each band covers, at least one per band. */
function bandBins(hertzPerBin: number, binCount: number): { first: number; last: number }[] {
  const ratio = HIGHEST_HERTZ / LOWEST_HERTZ;
  return Array.from({ length: BAND_COUNT }, (_, band) => {
    const lowHertz = LOWEST_HERTZ * ratio ** (band / BAND_COUNT);
    const highHertz = LOWEST_HERTZ * ratio ** ((band + 1) / BAND_COUNT);
    const first = Math.min(Math.round(lowHertz / hertzPerBin), binCount - 1);
    const last = Math.min(Math.max(Math.round(highHertz / hertzPerBin) - 1, first), binCount - 1);
    return { first, last };
  });
}

/**
 * The band's total power in decibels. Summing (not averaging) the bins means the wider treble
 * bands collect more, which balances music's natural fall-off towards high pitches.
 */
function bandDecibels(spectrum: Float32Array, first: number, last: number): number {
  let power = 0;
  for (const decibels of spectrum.subarray(first, last + 1)) {
    power += 10 ** (decibels / 10);
  }
  return 10 * Math.log10(power);
}

/** What to tell the user when the microphone couldn't start. */
export function microphoneErrorMessage(error: unknown): string {
  if (error instanceof DOMException && error.name === "NotAllowedError") {
    return "The browser wasn't allowed to use the microphone. Allow it in this site's settings, then try again.";
  }
  if (error instanceof DOMException && error.name === "NotFoundError") {
    return "This device has no microphone the browser can use.";
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "The microphone couldn't start.";
}
