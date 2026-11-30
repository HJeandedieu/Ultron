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
    let attempts = 0;
    let socket: WebSocket | undefined;
    let retryTimer: number | undefined;
    let deadlineTimer: number | undefined;

    function disposeSocket(){
      window.clearTimeout(deadlineTimer);

      const previous = socket;
      socket = undefined;

      if (previous) {
        previous.onopen = null;
        previous.onmessage = null;
        previous.onerror = null;
        previous.onclose = null;
        previous.close();
      }
    }

    function disconnect(message: string, retry = true){
      if (cancelled) return;
      
      disposeSocket();
      window.clearTimeout(retryTimer);
      setStatus("disconnected")

      if (!retry) {
        setError(message);
        return;
      }

      const base = Math.min(30_000, 1000 * 2 ** attempts);
      const delay = Math.min(
        30_000,
        base * (1 + Math.random() * 0.2),
      );

      attempts = Math.min(attempts + 1, 5);

      setError(
        `${message} Retrying in ${Math.ceil(delay / 1000)} seconds.`
      );

      retryTimer = window.setTimeout(() => {
        void connect();
      }, delay)
    }
    

    function setDeadline(milliseconds: number, message: string) {
      window.clearTimeout(deadlineTimer);

      deadlineTimer = window.setTimeout(() => {
        disconnect(message);
      }, milliseconds);
    }

    async function connect() {
      if (cancelled) return;

      setStatus("connecting");

      try {
        const connection = await getConnection();

        if (cancelled) return;

        const url = new URL("/ws", connection.baseUrl);
        url.protocol = url.protocol === "https:" ? "wss:" : "ws:";

        const currentSocket = new WebSocket(url);
        socket = currentSocket;

        let authenticated = false;

        setDeadline(
          10_000,
          "Live updates could not connect or authenticate."
        )
        currentSocket.onopen = () => {
          if (cancelled || socket !== currentSocket) return;

          setStatus("authenticating");

          currentSocket.send(
            JSON.stringify({
              type: "authenticate",
              token: connection.sessionToken,
            }),
          );
        };

        currentSocket.onmessage = (message) => {
          if (cancelled || socket !== currentSocket) return;

          let event: BackendEvent;

          try {
            const parsed: unknown = JSON.parse(message.data);

            if (!isBackendEvent(parsed)) {
              throw new Error("Invalid event");
            }

            event = parsed;
          } catch {
            disconnect("Invalid live-update message.", false);
            return;
          }

          if (event.event === "SESSION_READY") {
            if (event.data.api_version !== "v1") {
              disconnect("Unsupported live-update API version.", false);
              return;
            }

            authenticated = true;
            attempts = 0;
            setError(null);
            setStatus("connected");
            setDeadline(75_000, "Live updates stopped responding.")
          }

          if (!authenticated) {
            disconnect("Received an event before authentication.", false);
            return;
          }

          if (event.event === "HEARTBEAT") {
            setDeadline(75_000, "Live updates stopped responding.");
            return;
          }

          callbackRef.current?.(event);
        };

        currentSocket.onerror = () => {
          if (!cancelled && socket == currentSocket){
            setError("Live-update connection failed.")
          }
        };

        currentSocket.onclose = (event) => {
          if (cancelled || socket !== currentSocket) return;

          if (event.code === 4401) {
            disconnect(
              "Authentication failed. Restart Ultron.",
              false,
            );
          } else if (event.code === 4403) {
            disconnect("The backend rejected this origin.", false);
          } else {
            disconnect("Live updates disconnected")
          }
        };
      } catch {
        disconnect("Could not initialize live updates.")
      }
    }

    void connect();

    return () => {
      cancelled = true;
      window.clearTimeout(retryTimer);
      disposeSocket()
    };
  }, []);

  return { status, error };
}
