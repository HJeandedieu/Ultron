import { invoke } from "@tauri-apps/api/core";
import type { BackendConnection, Health } from "./types";

let connectionPromise: Promise<BackendConnection> | undefined;

function getConnection(): Promise<BackendConnection> {
    if(!connectionPromise) {
        connectionPromise = invoke<BackendConnection>(
            "get_backend_connection",
        ).catch(() => {
            connectionPromise = undefined;

            throw new Error(
                "Could not obtain backend connection details. Open Ultron through Tauri.",
            );
        });
    }

    return connectionPromise;
}

export class ApiError extends Error {
    readonly status: number;

    constructor(status: number, message: string) {
        super(message);
        this.name = "ApiError";
        this.status = status;
    }
}

async function apiGet<T>(path: string): Promise<T> {
    const controller = new AbortController();

    const timeout = window.setTimeout(() => {
        controller.abort();
    }, 5000);

    try{
        const connection = await getConnection();
        controller.signal.throwIfAborted();

        const response = await fetch(`${connection.baseUrl}${path}`, {
            method: "GET",
            headers: {
                "X-Ultron-Token": connection.sessionToken,
            },
            signal: controller.signal,
            credentials: "omit",
            cache: "no-store",
            redirect: "error"
        });

        if(!response.ok) {
            const message = 
                response.status === 401
                    ? "Authentication failed. Restart Ultron and try again."
                    : `Backend request failed with HTTP ${response.status}.`;

            throw new ApiError(response.status, message);
        }

        return (await response.json()) as T;
    } catch (error) {
        if (error instanceof ApiError) {
            throw error;
        }

        if(controller.signal.aborted) {
            throw new Error("The backend request timed out.");
        }

        if (error instanceof TypeError) {
            throw new Error(
                "Could not reach the backend. Check that it is running and CORS is configured.",
            );
        }

        throw error;
    } finally {
        window.clearTimeout(timeout);
    }
}

export function getHealth(): Promise<Health> {
    return apiGet<Health>("/api/health");
}