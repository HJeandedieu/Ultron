import { useEffect, useState } from "react";
import { getHealth } from "../lib/api";
import type { Health } from "../lib/types";

type ConnectionState = 
    | { status: "connecting" }
    | { status: "connected"; health: Health }
    | { status: "failed"; message: string }


function DashboardWindow() {
    const [connection, setConnection] = useState<ConnectionState>({
        status: "connecting",
    })

    const [attempt, setAttempt] = useState(0);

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

  return (
    <section className="container">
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
      </section>
    </section>
  )
}

export { DashboardWindow }