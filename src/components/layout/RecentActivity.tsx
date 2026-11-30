import { useEffect, useState } from "react";
import { getActivityLog } from "@/lib/api";
import type { Activity } from "@/lib/types";
import { Card, CardHeader, CardContent } from "../ui/card";

type RequestState =
  | { status: "loading" }
  | { status: "ready" }
  | { status: "failed"; error: string };

export function RecentActivity({ counter }: { counter: number }) {
  const [activities, setActivities] = useState<Activity[]>([]);
  const [requestState, setRequestState] = useState<RequestState>({
    status: "loading",
  });

  useEffect(() => {
    let cancelled = false;

    async function fetchActivity() {
      setRequestState({ status: "loading" });

      try {
        const records = await getActivityLog();

        if (cancelled) return;

        setActivities(records);
        setRequestState({ status: "ready" });
      } catch (error: unknown) {
        if (cancelled) return;

        setRequestState({
          status: "failed",
          error:
            error instanceof Error
              ? error.message
              : "Could not load activity.",
        });
      }
    }

    void fetchActivity();

    return () => {
      cancelled = true;
    };
  }, [counter]);

  return (
    <Card>
      <CardHeader>
        <h2>Recent activity</h2>
      </CardHeader>

      <CardContent>
        {requestState.status === "loading" && (
          <p role="status">Loading activity…</p>
        )}

        {requestState.status === "failed" && (
          <p role="alert">{requestState.error}</p>
        )}

        {requestState.status === "ready" && activities.length === 0 && (
          <p>No activity yet.</p>
        )}

        {activities.length > 0 && (
          <ul>
            {activities.map((activity) => (
              <li key={activity.id}>
                <p>{activity.summary}</p>
                <p>
                  {activity.action_type} — {activity.status}
                </p>

                <time dateTime={activity.created_at}>
                  {new Date(activity.created_at).toLocaleString()}
                </time>

                {activity.error_code && (
                  <p>Error: {activity.error_code}</p>
                )}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}