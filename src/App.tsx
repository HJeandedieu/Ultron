import { lazy, Suspense, useEffect, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { getHealth } from "@/lib/api";
import StartupScreen from "@/components/layout/StartupScreen";
import "./App.css";

const DashboardWindow = lazy(() =>
  import("./windows/DashboardWindow").then((module) => ({
    default: module.DashboardWindow,
  })),
);

const HudWindow = lazy(() =>
  import("./windows/HudWindow").then((module) => ({
    default: module.HudWindow,
  })),
);

type StartupState =
  | { status: "starting" }
  | { status: "ready" }
  | { status: "failed"; message: string };

/*
 * Share the request across React StrictMode's effect re-runs.
 * Each window has its own frontend context; the existing Rust
 * process mutex prevents simultaneous requests spawning two backends.
 */
let startupRequest: Promise<void> | undefined;

function ensureBackend(): Promise<void> {
  if (!startupRequest) {
    startupRequest = (async () => {
      await invoke<void>("restart_backend");

      // Also verify readiness if Rust found an existing live process.
      const health = await getHealth();

      if (health.status !== "ok" || health.api_version !== "v1") {
        throw new Error("The local service is not ready.");
      }
    })().catch((error: unknown) => {
      startupRequest = undefined;
      throw error;
    });
  }

  return startupRequest;
}

function App() {
  const [windowLabel] = useState(() => getCurrentWindow().label);

  const [startup, setStartup] = useState<StartupState>({
    status: "starting",
  });

  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const startedAt = performance.now();

    setStartup({ status: "starting" });

    ensureBackend()
      .then(() => {
        if (cancelled) return;

        console.info(
          `Ultron backend ready after ${Math.round(
            performance.now() - startedAt,
          )} ms from frontend startup check`,
        );

        setStartup({ status: "ready" });
      })
      .catch((error: unknown) => {
        if (cancelled) return;

        setStartup({
          status: "failed",
          message: error instanceof Error ? error.message : String(error),
        });
      });

    return () => {
      cancelled = true;
    };
  }, [attempt]);

  useEffect(() => {
    if (windowLabel !== "hud") return;

    function handleKeyDown(event: KeyboardEvent) {
      if (event.key !== "Escape") return;

      event.preventDefault();

      void getCurrentWindow()
        .hide()
        .catch((error) => {
          console.error("Could not hide HUD:", error);
        });
    }

    window.addEventListener("keydown", handleKeyDown);

    return () => {
      window.removeEventListener("keydown", handleKeyDown);
    };
  }, [windowLabel]);

  useEffect(() => {
    performance.mark("ultron-react-mounted");

    const htmlStart = performance.getEntriesByName("ultron-html-start")[0];

    if (htmlStart) {
      console.info(
        `HTML to React mount: ${Math.round(
          performance.now() - htmlStart.startTime,
        )} ms`,
      );
    }

    let secondFrame: number | undefined;

    const firstFrame = requestAnimationFrame(() => {
      secondFrame = requestAnimationFrame(() => {
        document.getElementById("boot-screen")?.remove();
      });
    });

    return () => {
      cancelAnimationFrame(firstFrame);

      if (secondFrame !== undefined) {
        cancelAnimationFrame(secondFrame);
      }
    };
  }, []);

  if (startup.status === "failed") {
    return (
      <StartupScreen
        error={startup.message}
        onRetry={() => {
          setStartup({ status: "starting" });
          setAttempt((previous) => previous + 1);
        }}
      />
    );
  }

  if (startup.status === "starting") {
    return <StartupScreen />;
  }

  return (
    <Suspense fallback={<StartupScreen />}>
      {windowLabel === "dashboard" ? (
        <DashboardWindow />
      ) : windowLabel === "hud" ? (
        <HudWindow />
      ) : (
        <p role="alert">Unknown Ultron window.</p>
      )}
    </Suspense>
  );
}

export default App;
