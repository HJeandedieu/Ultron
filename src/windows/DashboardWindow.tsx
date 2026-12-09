import { useEffect, useState } from "react";
import { getHealth } from "@/lib/api";
import type { Health } from "@/lib/types";
import { useBackendEvents } from "@/hooks/useBackendEvents";
import { RecentActivity } from "@/components/layout/RecentActivity";
import { TrackingToggle } from "@/components/layout/TrackingToggle";
import { StartupPanel } from "@/components/layout/StartupPanel";
import IconRail from "@/components/layout/IconRail";
import Sidebar from "@/components/layout/Sidebar";
import type { PageId } from "@/lib/types";
import { invoke } from "@tauri-apps/api/core";

type ConnectionState =
  | { status: "connecting" }
  | { status: "connected"; health: Health }
  | { status: "failed"; message: string };

function DashboardWindow() {
  const [connection, setConnection] = useState<ConnectionState>({
    status: "connecting",
  });

  const [attempt, setAttempt] = useState(0);
  const [activityRefreshCounter, setActivityRefreshCounter] = useState(0);
  const [startupRefreshCounter, setStartupRefreshCounter] = useState(0);
  const [activePage, setActivePage] = useState<PageId>("home");
  const [collapsed, setCollapsed] = useState<boolean>(false);

  useEffect(() => {
    let cancelled = false;

    setConnection({ status: "connecting" });

    getHealth()
      .then((health) => {
        if (!cancelled) {
          setConnection({
            status: "connected",
            health,
          });
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setConnection({
            status: "failed",
            message:
              error instanceof Error
                ? error.message
                : "An unexpected connection error occurred.",
          });
        }
      });

    return () => {
      cancelled = true;
    };
  }, [attempt]);

  const { status: eventsStatus, error: eventsError } = useBackendEvents(
    (event) => {
      if (event.event === "SESSION_READY") {
        setAttempt((previous) => previous + 1);
      }

      if (
        event.event === "SESSION_READY" ||
        event.event === "COMMAND_UPDATED" ||
        event.event === "ACTIVITY_CREATED" ||
        event.event === "STARTUP_CHANGED"
      ) {
        setActivityRefreshCounter((previous) => previous + 1);
      }

      if (
        event.event === "SESSION_READY" ||
        event.event === "STARTUP_CHANGED" ||
        event.event === "STARTUP_SUGGESTION"
      ) {
        setStartupRefreshCounter((previous) => previous + 1);
      }
    },
  );

  const [restarting, setRestarting] = useState(false);
  const [restartError, setRestartError] = useState<string | null>(null);

  async function handleBackendRestart() {
    if (restarting) return;

    setRestarting(true);
    setRestartError(null);

    try {
      await invoke("restart_backend");

      // Refresh the dashboard's HTTP health information.
      setAttempt((previous) => previous + 1);
    } catch (error: unknown) {
      setRestartError(error instanceof Error ? error.message : String(error));
    } finally {
      setRestarting(false);
    }
  }

  return (
    <div className="flex min-h-dvh overflow-hidden">
      <IconRail activePage={activePage} onNavigate={setActivePage} collapsed={collapsed} onExpand={() => setCollapsed(false)} />
      
      {!collapsed && (
        <Sidebar
          activePage={activePage}
          onNavigate={setActivePage}
          onCollapse={() => setCollapsed(true)}
        />
      )}

      <main className="min-w-0 flex-1 overflow-y-auto">
        <div className="container">
          {activePage === "home" && (
            <>
              <h1>Ultron</h1>

              <section aria-labelledby="connection-heading">
                <h2 id="connection-heading">Backend connection</h2>

                <div role="status" aria-live="polite">
                  {connection.status === "connecting" && (
                    <p>Connecting to the backend…</p>
                  )}

                  {connection.status === "connected" && (
                    <>
                      <p>Connected</p>

                      <dl>
                        <dt>Backend status</dt>
                        <dd>{connection.health.status}</dd>

                        <dt>Version</dt>
                        <dd>{connection.health.version}</dd>

                        <dt>API version</dt>
                        <dd>{connection.health.api_version}</dd>

                        <dt>Uptime when checked</dt>
                        <dd>{connection.health.uptime_sec} seconds</dd>

                        <dt>AI mode</dt>
                        <dd>{connection.health.ai_mode}</dd>
                      </dl>
                    </>
                  )}

                  {connection.status === "failed" && (
                    <p>{connection.message}</p>
                  )}
                </div>

                <button
                  type="button"
                  disabled={connection.status === "connecting"}
                  onClick={() => setAttempt((previous) => previous + 1)}
                >
                  {connection.status === "failed"
                    ? "Retry connection"
                    : "Refresh status"}
                </button>
                {eventsStatus === "disconnected" && (
                  <button
                    type="button"
                    onClick={handleBackendRestart}
                    disabled={restarting}
                  >
                    {restarting ? "Recovering backend ..." : "Recover backend"}
                  </button>
                )}

                {restartError && <p role="alert">{restartError}</p>}
                {connection.status === "failed" && (
                  <p role="alert">
                    HTTP health check failed: {connection.message}
                  </p>
                )}

                {eventsError && <p role="alert">{eventsError}</p>}
              </section>
            </>
          )}

          {activePage === "activity" && (
            <>
              <h1>Activity</h1>
              <RecentActivity counter={activityRefreshCounter} />
            </>
          )}

          {activePage === "settings" && (
            <>
              <h1>Settings</h1>
              <TrackingToggle />
              <StartupPanel
                refreshCounter={startupRefreshCounter}
                onChanged={() => {
                  setActivityRefreshCounter((previous) => previous + 1);
                }}
              />
            </>
          )}
        </div>
      </main>
    </div>
  );
}

export { DashboardWindow };
