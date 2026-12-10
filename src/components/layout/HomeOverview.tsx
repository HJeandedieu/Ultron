import { useEffect, useState } from "react";
import { ArrowRight, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { getActivityLog, getStartupApps } from "@/lib/api";
import type { Activity, PageId } from "@/lib/types";

type HomeOverviewProps = {
  activityCounter: number;
  startupCounter: number;
  onNavigate: (page: PageId) => void;
};

type LoadState<T> =
  | { status: "loading" }
  | { status: "ready"; data: T[] }
  | { status: "failed"; message: string };

/* Shared loading logic for the two independent panels. */
function useOverviewData<T>(
  load: () => Promise<T[]>,
  counter: number,
) {
  const [state, setState] = useState<LoadState<T>>({
    status: "loading",
  });
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    let cancelled = false;

    setState({ status: "loading" });

    load()
      .then((data) => {
        if (!cancelled) {
          setState({ status: "ready", data });
        }
      })
      .catch((error: unknown) => {
        if (!cancelled) {
          setState({
            status: "failed",
            message:
              error instanceof Error
                ? error.message
                : "Could not load this overview.",
          });
        }
      });

    return () => {
      cancelled = true;
    };
  }, [load, counter, retry]);

  return {
    state,
    refresh: () => setRetry((previous) => previous + 1),
  };
}

const activityLabels: Record<Activity["status"], string> = {
  success: "Completed",
  failed: "Failed",
  skipped: "Skipped",
  outcome_unknown: "Outcome unknown",
};

export default function HomeOverview({
  activityCounter,
  startupCounter,
  onNavigate,
}: HomeOverviewProps) {
  const activity = useOverviewData(getActivityLog, activityCounter);
  const startup = useOverviewData(getStartupApps, startupCounter);

  const recent =
    activity.state.status === "ready"
      ? [...activity.state.data]
          .sort(
            (a, b) =>
              new Date(b.created_at).getTime() -
              new Date(a.created_at).getTime(),
          )
          .slice(0, 4)
      : [];

  const startupApps =
    startup.state.status === "ready" ? startup.state.data : [];

  const pending = startupApps.filter(
    (app) => app.suggestion_status === "pending",
  );

  const approved = startupApps.filter(
    (app) =>
      app.suggestion_status === "approved" && app.is_auto_start,
  );

  return (
    <div className="grid min-w-0 grid-cols-1 gap-4 xl:grid-cols-2">
      <section
        className="panel flex min-w-0 flex-col gap-4"
        aria-labelledby="home-activity-heading"
        aria-busy={activity.state.status === "loading"}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 id="home-activity-heading">Recent activity</h2>

          <Button
            type="button"
            variant="ghost"
            onClick={() => onNavigate("activity")}
          >
            View all
            <ArrowRight aria-hidden="true" />
          </Button>
        </div>

        {activity.state.status === "loading" && (
          <p role="status" className="text-caption">
            Loading activity…
          </p>
        )}

        {activity.state.status === "failed" && (
          <div className="space-y-3">
            <p role="alert" className="status-notice">
              {activity.state.message}
            </p>

            <Button
              type="button"
              variant="outline"
              onClick={activity.refresh}
            >
              <RefreshCw aria-hidden="true" />
              Retry
            </Button>
          </div>
        )}

        {activity.state.status === "ready" && (
          recent.length === 0 ? (
            <div className="space-y-1 py-4">
              <p className="font-medium">No activity yet</p>
              <p className="text-caption">
                Saved command results will appear here.
              </p>
            </div>
          ) : (
            <ul>
              {recent.map((item) => (
                <li key={item.id} className="activity-row">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <p className="min-w-0 flex-1 wrap-break-word font-medium">
                      {item.summary}
                    </p>

                    <span className="rounded-md border px-2 py-0.5 text-xs">
                      {activityLabels[item.status]}
                    </span>
                  </div>

                  <time
                    dateTime={item.created_at}
                    className="text-caption mt-1 block"
                  >
                    {new Date(item.created_at).toLocaleString()}
                  </time>
                </li>
              ))}
            </ul>
          )
        )}
      </section>

      <section
        className="panel flex min-w-0 flex-col gap-4"
        aria-labelledby="home-startup-heading"
        aria-busy={startup.state.status === "loading"}
      >
        <div>
          <h2 id="home-startup-heading">Startup approvals</h2>
          <p className="text-caption mt-1">
            Review app suggestions based on your recorded usage.
          </p>
        </div>

        {startup.state.status === "loading" && (
          <p role="status" className="text-caption">
            Loading approvals…
          </p>
        )}

        {startup.state.status === "failed" && (
          <div className="space-y-3">
            <p role="alert" className="status-notice">
              {startup.state.message}
            </p>

            <Button
              type="button"
              variant="outline"
              onClick={startup.refresh}
            >
              <RefreshCw aria-hidden="true" />
              Retry
            </Button>
          </div>
        )}

        {startup.state.status === "ready" && (
          <>
            <dl className="grid grid-cols-2 gap-3">
              <div className="rounded-lg bg-muted p-3">
                <dt className="text-caption">Awaiting approval</dt>
                <dd className="mt-1 text-2xl font-semibold tabular-nums">
                  {pending.length}
                </dd>
              </div>

              <div className="rounded-lg bg-muted p-3">
                <dt className="text-caption">Approved rules enabled</dt>
                <dd className="mt-1 text-2xl font-semibold tabular-nums">
                  {approved.length}
                </dd>
              </div>
            </dl>

            {pending.length > 0 ? (
              <ul>
                {pending.slice(0, 3).map((app) => (
                  <li key={app.id} className="activity-row">
                    <p className="wrap-break-word font-medium">
                      {app.display_name}
                    </p>
                    <p className="text-caption">
                      {app.launch_count_7d} launches across{" "}
                      {app.active_days_7d} days in the last week
                    </p>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-caption">
                No suggestions awaiting approval.
              </p>
            )}

            <p className="text-caption">
              Approval saves a rule; it does not open the app.
            </p>
          </>
        )}

        <Button
          type="button"
          variant="outline"
          className="mt-auto self-start"
          onClick={() => onNavigate("settings")}
        >
          Review in Settings
          <ArrowRight aria-hidden="true" />
        </Button>
      </section>
    </div>
  );
}