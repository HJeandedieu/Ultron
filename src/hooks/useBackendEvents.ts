import { useEffect, useRef, useState } from "react";
import { getConnection } from "@/lib/api";
import type { BackendEvent } from "@/lib/types";

type ConnectionStatus =
  "connecting" | "authenticating" | "connected" | "disconnected";

function isBackendEvent(value: unknown): value is BackendEvent {
  if (typeof value !== "object" || value === null) {
    return false;
  }

  const event = value as Record<string, unknown>;

  return (
    typeof event.event_id === "string" &&
    typeof event.event === "string" &&
    typeof event.occurred_at === "string" &&
    typeof event.data === "object" &&
    event.data !== null &&
    !Array.isArray(event.data)
  );
}

export function useBackendEvents(onEvent?: (event: BackendEvent) => void) {
  const [status, setStatus] = useState<ConnectionStatus>("connecting");
  const [error, setError] = useState<string | null>(null);

  const callbackRef = useRef(onEvent);

  useEffect(() => {
    callbackRef.current = onEvent;
  }, [onEvent]);

  useEffect(() => {
    let cancelled = false;
    let socket: WebSocket | undefined;
    let authenticationTimer: number | undefined;
    let heartbeatTimer: number | undefined;
    let authenticated = false;

    function clearTimers() {
      window.clearTimeout(authenticationTimer);
      window.clearTimeout(heartbeatTimer);
    }

    function fail(message: string) {
      if (cancelled) return;

      clearTimers();
      setError(message);
      setStatus("disconnected");
      socket?.close();
    }

    function resetHeartbeatDeadline() {
      window.clearTimeout(heartbeatTimer);

      heartbeatTimer = window.setTimeout(() => {
        fail("Live updates stopped responding.");
      }, 75_000);
    }

    async function connect() {
      try {
        const connection = await getConnection();

        if (cancelled) return;

        const url = new URL("/ws", connection.baseUrl);
        url.protocol = url.protocol === "https:" ? "wss:" : "ws:";

        socket = new WebSocket(url);

        authenticationTimer = window.setTimeout(() => {
          fail("Live updates could not connect or authenticate.");
        }, 10_000);

        socket.onopen = () => {
          if (cancelled) return;

          setStatus("authenticating");

          socket?.send(
            JSON.stringify({
              type: "authenticate",
              token: connection.sessionToken,
            }),
          );
        };

        socket.onmessage = (message) => {
          if (cancelled) return;

          let event: BackendEvent;

          try {
            const parsed: unknown = JSON.parse(message.data);

            if (!isBackendEvent(parsed)) {
              throw new Error("Invalid event");
            }

            event = parsed;
          } catch {
            fail("The backend sent an invalid live-update message.");
            return;
          }

          if (event.event === "SESSION_READY") {
            if (event.data.api_version !== "v1") {
              fail("Unsupported live-update API version.");
              return;
            }

            authenticated = true;
            window.clearTimeout(authenticationTimer);
            setError(null);
            setStatus("connected");
            resetHeartbeatDeadline();
          }

          if (!authenticated) {
            fail("Received an event before authentication completed.");
            return;
          }

          if (event.event === "HEARTBEAT") {
            resetHeartbeatDeadline();
            return;
          }

          callbackRef.current?.(event);
        };

        socket.onerror = () => {
          fail("Could not connect to live updates.");
        };

        socket.onclose = (event) => {
          if (cancelled) return;

          clearTimers();
          setStatus("disconnected");

          if (event.code === 4401) {
            setError("Live-update authentication failed.");
          } else if (event.code === 4403) {
            setError("The backend rejected this window's origin.");
          } else {
            setError((previous) => previous ?? "Live updates disconnected.");
          }
        };
      } catch {
        fail("Could not initialize the live-update connection.");
      }
    }

    void connect();

    return () => {
      cancelled = true;
      clearTimers();

      if (socket) {
        socket.onopen = null;
        socket.onmessage = null;
        socket.onerror = null;
        socket.onclose = null;
        socket.close();
      }
    };
  }, []);

  return { status, error };
}
