import { useEffect, useRef, useState } from "react";
import {
  dismissStartupApp,
  getStartupApps,
  toggleStartupApp,
} from "@/lib/api";
import type { StartupApp } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";

interface StartupPanelProps {
  refreshCounter: number;
  onChanged: () => void;
}

function errorMessage(error: unknown): string {
  return error instanceof Error
    ? error.message
    : "Could not update startup settings.";
}

export function StartupPanel({
  refreshCounter,
  onChanged,
}: StartupPanelProps) {
  const [apps, setApps] = useState<StartupApp[]>([]);
  const [loading, setLoading] = useState(true);
  const [pendingId, setPendingId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [notice, setNotice] = useState("");
  const [retry, setRetry] = useState(0);

  // Invalidates older list requests when a mutation starts.
  const requestVersion = useRef(0);
  const saving = useRef(false);

  useEffect(() => {
    let cancelled = false;
    const version = ++requestVersion.current;

    async function loadApps() {
      setLoading(true);
      setError(null);

      try {
        const result = await getStartupApps();

        if (!cancelled && version === requestVersion.current) {
          setApps(result);
        }
      } catch (error: unknown) {
        if (!cancelled && version === requestVersion.current) {
          setError(errorMessage(error));
        }
      } finally {
        if (!cancelled && version === requestVersion.current) {
          setLoading(false);
        }
      }
    }

    void loadApps();

    return () => {
      cancelled = true;
    };
  }, [refreshCounter, retry]);

async function changeApp(
  app: StartupApp,
  action: "enable" | "disable" | "dismiss",
) {
  if (saving.current) return;

  saving.current = true;
  ++requestVersion.current;
  setPendingId(app.id);
  setActionError(null);
  setNotice("");

  try {
    const updated =
      action === "dismiss"
        ? await dismissStartupApp(app.id)
        : await toggleStartupApp(app.id, action === "enable");

    setApps((previous) =>
      previous.flatMap((item) => {
        if (item.id !== updated.id) return [item];

        if (
          updated.suggestion_status === "dismissed" &&
          !updated.is_auto_start
        ) {
          return [];
        }

        return [updated];
      }),
    );

    setNotice(
      action === "enable"
        ? `Startup approval saved for ${app.display_name}.`
        : action === "disable"
          ? `Startup disabled for ${app.display_name}.`
          : `Suggestion dismissed for ${app.display_name}.`,
    );

    onChanged();
  } catch (error: unknown) {
    setActionError(
      `${errorMessage(error)} Refreshing the saved state; review it before retrying.`,
    );
  } finally {
    saving.current = false;
    setPendingId(null);

    // Refresh persisted state without clearing the action error.
    setRetry((value) => value + 1);
  }
}

  const busy = loading || pendingId !== null;

  return (
    <section
      aria-labelledby="startup-heading"
      aria-busy={busy}
      className="space-y-4 rounded-xl border p-5"
    >
      <div className="flex items-center justify-between gap-4">
        <div>
          <h2 id="startup-heading" className="text-lg font-semibold">
            Smart Startup
          </h2>
          <p className="text-sm text-muted-foreground">
            Review suggestions based on your recent app usage.
            Approval saves a rule without opening the app.
          </p>
        </div>

        <Button
          type="button"
          variant="outline"
          disabled={busy}
          onClick={() => setRetry((value) => value + 1)}
        >
          {loading ? "Loading…" : "Refresh"}
        </Button>
      </div>

      {actionError && (
  <div role="alert" className="space-y-2">
    <p>{actionError}</p>
    <Button
      type="button"
      variant="outline"
      onClick={() => setActionError(null)}
    >
      Dismiss message
    </Button>
  </div>
)}

      {error && <p role="alert">{error}</p>}

      <p role="status" aria-live="polite" className="text-sm">
        {notice}
      </p>

      {!loading && !error && apps.length === 0 && (
        <p className="text-sm text-muted-foreground">
          No startup suggestions yet. With tracking enabled, suggestions
          appear after at least five launches across three days in the
          previous seven days.
        </p>
      )}

      <ul className="space-y-3">
        {apps.map((app) => (
          <li
            key={app.id}
            className="space-y-3 rounded-lg border p-4"
          >
            <div>
              <h3 className="font-medium">{app.display_name}</h3>
              <p className="break-all text-xs text-muted-foreground">
                {app.exe_path}
              </p>
              <p className="mt-1 text-sm text-muted-foreground">
                {app.launch_count_7d} launches across{" "}
                {app.active_days_7d} days this week
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              {app.suggestion_status === "pending" ? (
                <>
                  <Button
                    type="button"
                    disabled={busy}
                    onClick={() => void changeApp(app, "enable")}
                  >
                    Approve startup
                  </Button>

                  <Button
                    type="button"
                    variant="outline"
                    disabled={busy}
                    onClick={() => void changeApp(app, "dismiss")}
                  >
                    Dismiss
                  </Button>
                </>
              ) : (
                <label className="flex items-center gap-3 text-sm">
                  <Switch
                    checked={app.is_auto_start}
                    disabled={busy}
                    aria-label={`Startup for ${app.display_name}`}
                    onCheckedChange={(checked) =>
                      void changeApp(
                        app,
                        checked ? "enable" : "disable",
                      )
                    }
                  />
                  {app.is_auto_start
                    ? "Approved for startup"
                    : "Startup disabled"}
                </label>
              )}

              {pendingId === app.id && (
                <span className="text-sm text-muted-foreground">
                  Saving…
                </span>
              )}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}