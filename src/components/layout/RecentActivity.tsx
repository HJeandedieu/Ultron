import { useEffect, useState } from "react";
import { Activity as ActivityIcon, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { getActivityLog } from "@/lib/api";
import type { Activity } from "@/lib/types";

type RequestState =
  | { status: "loading" }
  | { status: "ready" }
  | { status: "failed"; message: string };

const statusLabels: Record<Activity["status"], string> = {
  success: "Completed",
  failed: "Failed",
  skipped: "Skipped",
  outcome_unknown: "Outcome unknown",
};

function formatAction(value: string) {
  return value
    .toLowerCase()
    .replace(/_/g, " ")
    .replace(/^\w/, (letter) => letter.toUpperCase());
}

export function RecentActivity({ counter }: { counter: number }) {
  const [activities, setActivities] = useState<Activity[]>([]);
  const [request, setRequest] = useState<RequestState>({
    status: "loading",
  });
  const [retry, setRetry] = useState(0);
  const [lastLoaded, setLastLoaded] = useState<Date | null>(null);

  useEffect(() => {
    let cancelled = false;

    setRequest({ status: "loading" });

    getActivityLog()
      .then((records) => {
        if (cancelled) return;

        setActivities(
          [...records].sort(
            (a, b) =>
              new Date(b.created_at).getTime() -
                new Date(a.created_at).getTime() ||
              b.id - a.id,
          ),
        );

        setLastLoaded(new Date());
        setRequest({ status: "ready" });
      })
      .catch((error: unknown) => {
        if (cancelled) return;

        setRequest({
          status: "failed",
          message:
            error instanceof Error
              ? error.message
              : "Could not load activity.",
        });
      });

    return () => {
      cancelled = true;
    };
  }, [counter, retry]);

  const loading = request.status === "loading";
  const hasRecords = activities.length > 0;

  return (
    <section
      className="panel flex min-w-0 flex-col gap-4"
      aria-labelledby="activity-history-heading"
      aria-busy={loading}
    >
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div className="space-y-1">
          <h2 id="activity-history-heading">History</h2>
          <p className="text-caption">
            Your latest 50 saved activity entries, stored locally.
          </p>
        </div>

        <Button
          type="button"
          variant="outline"
          disabled={loading}
          onClick={() => setRetry((previous) => previous + 1)}
        >
          <RefreshCw
            aria-hidden="true"
            className={loading ? "animate-spin" : ""}
          />
          {loading
            ? "Loading…"
            : request.status === "failed"
              ? "Retry"
              : "Refresh"}
        </Button>
      </header>

      {loading && (
        <p role="status" className="text-caption">
          {hasRecords
            ? "Refreshing activity. Showing previously loaded entries."
            : "Loading activity…"}
        </p>
      )}

      {request.status === "failed" && (
        <div role="alert" className="status-notice">
          <div className="space-y-1">
            <p>Activity could not be refreshed.</p>
            <p className="text-caption">{request.message}</p>

            {hasRecords && (
              <p className="text-caption">
                These are previously loaded entries and may be out of date.
              </p>
            )}
          </div>
        </div>
      )}

      {request.status === "ready" && !hasRecords && (
        <div className="flex flex-col items-center gap-2 py-12 text-center">
          <ActivityIcon
            aria-hidden="true"
            className="mb-1 size-7 text-muted-foreground"
          />
          <p className="font-medium">No activity yet</p>
          <p className="text-caption">
            Saved command results will appear here.
          </p>
        </div>
      )}

      {hasRecords && (
        <ul className="divide-y">
          {activities.map((item) => (
            <li key={item.id}>
              <details className="group">
                <summary className="cursor-pointer rounded-md py-4 hover:bg-muted/50">
                  <span className="ml-1 inline-flex w-[calc(100%-2rem)] flex-col gap-2 align-top sm:flex-row sm:items-start sm:justify-between sm:gap-4">
                    <span className="min-w-0 flex-1">
                      <span className="block break-words font-medium">
                        {item.summary}
                      </span>

                      <time
                        dateTime={item.created_at}
                        className="text-caption mt-1 block"
                      >
                        {new Date(item.created_at).toLocaleString()}
                      </time>
                    </span>

                    <span className="self-start rounded-md border px-2 py-0.5 text-xs">
                      {statusLabels[item.status]}
                    </span>
                  </span>
                </summary>

                <div className="mb-4 rounded-lg bg-muted p-4">
                  <dl className="grid grid-cols-1 gap-1 text-sm sm:grid-cols-[auto_1fr] sm:gap-x-6 sm:gap-y-3">
                    <dt className="text-muted-foreground">Action</dt>
                    <dd className="mb-2 break-words sm:mb-0">
                      {formatAction(item.action_type)}
                    </dd>

                    <dt className="text-muted-foreground">Status</dt>
                    <dd className="mb-2 sm:mb-0">
                      {statusLabels[item.status]}
                    </dd>

                    <dt className="text-muted-foreground">Recorded</dt>
                    <dd className="mb-2 sm:mb-0">
                      {new Date(item.created_at).toLocaleString()}
                    </dd>

                    {item.error_code && (
                      <>
                        <dt className="text-muted-foreground">
                          Error code
                        </dt>
                        <dd className="mb-2 break-all font-mono text-xs sm:mb-0">
                          {item.error_code}
                        </dd>
                      </>
                    )}
                  </dl>

                  {item.status === "outcome_unknown" && (
                    <p className="mt-3 text-sm">
                      Completion could not be confirmed. Check the result
                      before repeating the command.
                    </p>
                  )}

                  <details className="mt-3 border-t pt-3">
                    <summary className="cursor-pointer text-caption">
                      Technical details
                    </summary>

                    <dl className="mt-2 space-y-2 text-xs">
                      <div>
                        <dt className="text-muted-foreground">
                          Activity ID
                        </dt>
                        <dd>{item.id}</dd>
                      </div>

                      {item.command_id && (
                        <div>
                          <dt className="text-muted-foreground">
                            Command ID
                          </dt>
                          <dd className="break-all font-mono">
                            {item.command_id}
                          </dd>
                        </div>
                      )}
                    </dl>
                  </details>
                </div>
              </details>
            </li>
          ))}
        </ul>
      )}

      {lastLoaded && (
        <p className="text-caption border-t pt-3">
          Last loaded{" "}
          <time dateTime={lastLoaded.toISOString()}>
            {lastLoaded.toLocaleTimeString()}
          </time>
          . Refreshing history does not rerun commands.
        </p>
      )}
    </section>
  );
}