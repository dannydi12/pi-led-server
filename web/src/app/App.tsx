import { useState, type ReactNode } from "react";
import { useSession, useSignOut } from "../api/queries";
import { ErrorNotice, Loading } from "../components/States";
import { Effects } from "../features/effects/Effects";
import { Listen } from "../features/listen/Listen";
import { NowPlaying } from "../features/now-playing/NowPlaying";
import { Presets } from "../features/presets/Presets";
import { Schedules } from "../features/schedules/Schedules";
import { SignIn } from "../features/sign-in/SignIn";
import { ErrorBoundary } from "./ErrorBoundary";
import { EffectsIcon, ListenIcon, NowPlayingIcon, PresetsIcon, SchedulesIcon } from "./icons";
import { StripPreview } from "./StripPreview";

type Screen = "now-playing" | "presets" | "effects" | "schedules" | "listen";

/** Each screen, with a short label for the phone's tab bar and a full one for wider screens. */
const SCREENS: { screen: Screen; label: string; shortLabel: string; icon: ReactNode }[] = [
  { screen: "now-playing", label: "Now playing", shortLabel: "Now", icon: <NowPlayingIcon /> },
  { screen: "presets", label: "Presets", shortLabel: "Presets", icon: <PresetsIcon /> },
  { screen: "effects", label: "Effects", shortLabel: "Effects", icon: <EffectsIcon /> },
  { screen: "schedules", label: "Schedules", shortLabel: "Schedules", icon: <SchedulesIcon /> },
  { screen: "listen", label: "Listen", shortLabel: "Listen", icon: <ListenIcon /> },
];

export function App() {
  const session = useSession();
  if (session.isPending) {
    return <Loading label="Connecting to the strip" />;
  }
  if (session.isError) {
    return (
      <main className="mx-auto max-w-md p-6">
        <ErrorNotice
          title="Couldn't reach the strip's server"
          error={session.error}
          onRetry={() => void session.refetch()}
        />
      </main>
    );
  }
  if (!session.data) {
    return <SignIn />;
  }
  return <Remote />;
}

function Remote() {
  const [screen, setScreen] = useState<Screen>("now-playing");
  const signOut = useSignOut();

  return (
    <div className="min-h-dvh pb-[calc(5rem+env(safe-area-inset-bottom))] lg:pb-12">
      <header className="sticky top-0 z-20 overflow-hidden border-b border-line bg-night/85 backdrop-blur-xl">
        <div className="mx-auto max-w-5xl px-4 pt-[max(0.75rem,env(safe-area-inset-top))] lg:px-8">
          <div className="flex items-center justify-between gap-4">
            <p className="text-sm font-semibold tracking-[0.2em] text-ink uppercase">
              Pi <span className="text-glow">LED</span>
            </p>
            <nav aria-label="Screens" className="hidden gap-1 lg:flex">
              {SCREENS.map((item) => (
                <button
                  key={item.screen}
                  type="button"
                  aria-current={item.screen === screen ? "page" : undefined}
                  onClick={() => {
                    setScreen(item.screen);
                  }}
                  className="rounded-full px-4 py-1.5 text-sm text-ink-muted transition-colors hover:text-ink aria-[current=page]:bg-panel-raised aria-[current=page]:text-ink"
                >
                  {item.label}
                </button>
              ))}
            </nav>
            <button
              type="button"
              onClick={() => {
                signOut.mutate();
              }}
              className="text-xs text-ink-faint transition-colors hover:text-ink"
            >
              Sign out
            </button>
          </div>
          <div className="py-3">
            <StripPreview />
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 pt-6 lg:px-8">
        <ErrorBoundary key={screen}>
          <CurrentScreen screen={screen} />
        </ErrorBoundary>
      </main>

      <nav
        aria-label="Screens"
        className="fixed inset-x-0 bottom-0 z-20 border-t border-line bg-night/90 pb-[env(safe-area-inset-bottom)] backdrop-blur-xl lg:hidden"
      >
        <div className="mx-auto grid max-w-md grid-cols-5">
          {SCREENS.map((item) => (
            <button
              key={item.screen}
              type="button"
              aria-current={item.screen === screen ? "page" : undefined}
              onClick={() => {
                setScreen(item.screen);
              }}
              className="flex flex-col items-center gap-1 py-2.5 text-xs text-ink-faint transition-colors aria-[current=page]:text-glow"
            >
              {item.icon}
              {item.shortLabel}
            </button>
          ))}
        </div>
      </nav>
    </div>
  );
}

function CurrentScreen({ screen }: { screen: Screen }) {
  switch (screen) {
    case "now-playing":
      return <NowPlaying />;
    case "presets":
      return <Presets />;
    case "effects":
      return <Effects />;
    case "schedules":
      return <Schedules />;
    case "listen":
      return <Listen />;
  }
}
