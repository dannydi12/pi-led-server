import { useEffect, useRef, useState } from "react";
import { useEffects, useShowScene, useStripState } from "../../api/queries";
import { EmptyNotice, ErrorNotice, Loading, MutationError } from "../../components/States";
import { BAND_COUNT, microphoneErrorMessage, startListening, type StopListening } from "./microphone";

type Listening =
  { kind: "off" } | { kind: "starting" } | { kind: "on" } | { kind: "failed"; message: string };

const SILENCE = new Uint8Array(BAND_COUNT);

/** Lets this device's microphone be the strip's ears, for the effects that react to sound. */
export function Listen() {
  return (
    <div className="mx-auto grid max-w-4xl gap-4 lg:grid-cols-2 lg:items-start">
      <section className="rounded-3xl border border-line bg-panel p-5">
        <h1 className="text-2xl font-semibold tracking-tight">Listen</h1>
        <p className="mt-1 text-sm text-ink-muted">
          The sound-reactive effects follow the music this device hears. Keep this screen open while it
          listens.
        </p>
        {window.isSecureContext ? <Microphone /> : <InsecureContextNotice />}
      </section>
      <AudioEffects />
    </div>
  );
}

function InsecureContextNotice() {
  return (
    <div className="mt-5 rounded-2xl border border-line-strong bg-panel-raised p-4 text-sm leading-relaxed">
      <p className="font-medium text-ink">This browser won't share the microphone here.</p>
      <p className="mt-2 text-ink-muted">
        Browsers only let a page use the microphone when it's loaded over HTTPS, or from the same computer. To
        listen from a phone, run{" "}
        <code className="rounded bg-panel px-1.5 py-0.5 text-glow">tailscale serve --bg 8000</code> on the Pi
        (with the server's port, if it isn't 8000), then open the https address it prints on the phone.
      </p>
    </div>
  );
}

function Microphone() {
  const [listening, setListening] = useState<Listening>({ kind: "off" });
  const [levels, setLevels] = useState<Uint8Array>(SILENCE);
  const stopListening = useRef<StopListening | null>(null);
  const onScreen = useRef(false);

  // Leaving the screen lets go of the microphone.
  useEffect(() => {
    onScreen.current = true;
    return () => {
      onScreen.current = false;
      stopListening.current?.();
    };
  }, []);

  async function start() {
    setListening({ kind: "starting" });
    try {
      const stop = await startListening(setLevels, () => {
        stopListening.current = null;
        setLevels(SILENCE);
        setListening({ kind: "failed", message: "Lost the connection to the strip. Start listening again." });
      });
      // The browser's permission prompt doesn't block the page, so the user may have left the
      // screen while it was open; nothing would be left to stop the microphone then.
      if (!onScreen.current) {
        stop();
        return;
      }
      stopListening.current = stop;
      setListening({ kind: "on" });
    } catch (error) {
      setListening({ kind: "failed", message: microphoneErrorMessage(error) });
    }
  }

  function stop() {
    stopListening.current?.();
    stopListening.current = null;
    setLevels(SILENCE);
    setListening({ kind: "off" });
  }

  return (
    <div className="mt-5">
      <Bands levels={levels} />
      <div className="mt-5 flex items-center gap-3">
        {listening.kind === "on" ? (
          <button
            type="button"
            onClick={stop}
            className="rounded-xl border border-glow px-5 py-3 font-semibold text-glow"
          >
            Stop listening
          </button>
        ) : (
          <button
            type="button"
            disabled={listening.kind === "starting"}
            onClick={() => void start()}
            className="rounded-xl bg-glow px-5 py-3 font-semibold text-on-glow shadow-[0_0_32px] shadow-glow-soft transition-opacity disabled:opacity-50"
          >
            Use this device's microphone
          </button>
        )}
        {listening.kind === "on" && (
          <span className="flex items-center gap-2 text-sm text-live">
            <span className="size-2 animate-pulse rounded-full bg-live" />
            Streaming to the strip
          </span>
        )}
      </div>
      {listening.kind === "failed" && (
        <p role="alert" className="mt-3 text-sm text-danger">
          {listening.message}
        </p>
      )}
    </div>
  );
}

/** The loudness of each band, bass on the left. */
function Bands({ levels }: { levels: Uint8Array }) {
  return (
    <div
      aria-hidden
      className="flex h-32 items-end gap-0.5 rounded-2xl border border-line bg-night p-3 sm:gap-1"
    >
      {Array.from(levels, (level, band) => (
        <span
          key={band}
          className="flex-1 rounded-t-sm bg-linear-to-t from-glow-soft to-glow"
          style={{ height: `${String(Math.max(level / 255, 0.02) * 100)}%` }}
        />
      ))}
    </div>
  );
}

/** The effects that react to sound, each a tap away. */
function AudioEffects() {
  const effects = useEffects();
  const state = useStripState();
  const showScene = useShowScene();

  if (effects.isPending) {
    return <Loading label="Loading effects" />;
  }
  if (effects.isError) {
    return (
      <ErrorNotice
        title="Couldn't load the effects"
        error={effects.error}
        onRetry={() => void effects.refetch()}
      />
    );
  }
  const audioEffects = effects.data.filter((effect) => effect.category === "audio");
  return (
    <section className="rounded-3xl border border-line bg-panel p-5">
      <h2 className="text-xs font-medium tracking-widest text-ink-faint uppercase">Show a sound effect</h2>
      {audioEffects.length === 0 ? (
        <div className="mt-4">
          <EmptyNotice title="No sound-reactive effects">
            The server doesn't have any effects that react to sound yet.
          </EmptyNotice>
        </div>
      ) : (
        <ul className="mt-4 space-y-2">
          {audioEffects.map((effect) => {
            const showing = state.data?.scene.effect === effect.id;
            return (
              <li key={effect.id}>
                <button
                  type="button"
                  aria-pressed={showing}
                  disabled={showScene.isPending}
                  onClick={() => {
                    showScene.mutate({ effect: effect.id, params: {} });
                  }}
                  className="w-full rounded-2xl border border-line bg-panel-raised px-4 py-3 text-left transition-colors hover:border-line-strong aria-pressed:border-glow"
                >
                  <span className="flex items-center justify-between gap-3">
                    <span className="font-medium text-ink">{effect.name}</span>
                    {showing && <span className="text-xs text-glow">Showing</span>}
                  </span>
                  <span className="mt-0.5 block text-sm text-ink-muted">{effect.description}</span>
                </button>
              </li>
            );
          })}
        </ul>
      )}
      <div className="mt-3">
        <MutationError error={showScene.error} />
      </div>
    </section>
  );
}
