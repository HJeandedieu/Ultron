import { useEffect, useState } from "react";
import { getHealth } from "@/lib/api";
import { useBackendEvents } from "@/hooks/useBackendEvents";
import { RecentActivity } from "@/components/layout/RecentActivity";
import { TrackingToggle } from "@/components/layout/TrackingToggle";
import { StartupPanel } from "@/components/layout/StartupPanel";
import IconRail from "@/components/layout/IconRail";
import Sidebar from "@/components/layout/Sidebar";

import HomePage, {
   type ConnectionState,
} from "@/pages/HomePage";

import type { PageId } from "@/lib/types";
import { invoke } from "@tauri-apps/api/core";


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
    <div className="flex h-dvh overflow-hidden">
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
            <HomePage
            connection={connection}
            activityCounter={activityRefreshCounter}
            startupCounter={startupRefreshCounter}
            eventsStatus={eventsStatus}
            eventsError={eventsError}
            restarting={restarting}
            restartError={restartError}
            onRefresh={() => setAttempt((previous) => previous + 1)}
            onRecover={() => {
              void handleBackendRestart();
            }}
            onNavigate={setActivePage}
            />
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
