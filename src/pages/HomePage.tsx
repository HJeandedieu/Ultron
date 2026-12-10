import HomeOverview from "@/components/layout/HomeOverview";

import { Activity, RefreshCw, Server } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { Health, PageId } from "@/lib/types";


export type ConnectionState = 
    | { status: "connecting" }
    | { status: "connected"; health: Health }
    | { status: "failed"; message: string };

type HomePageProps = {
    connection: ConnectionState;
    activityCounter: number;
    startupCounter: number;
    eventsStatus: string;
    eventsError: string | null;
    restarting: boolean;
    restartError: string | null;
    onRefresh: () => void;
    onRecover: () => void;
    onNavigate: (page: PageId) => void;
};

export default function HomePage({
    connection,
    activityCounter,
    startupCounter,
    eventsStatus,
    eventsError,
    restarting,
    restartError,
    onRefresh,
    onRecover,
    onNavigate
}: HomePageProps) {
    const checking = connection.status === "connecting";
    const connected = connection.status === "connected";

    const connectionLabel = checking
        ? "Checking local service..."
        : connected
            ? "Local service connected"
            : "Local service unavailable";

    return (
        <div className="flex flex-col gap-section">
            <header className="flex flex-wrap items-start justify-between gap-4">
                <div className="space-y-1">
                    <h1>Welcome back!</h1>
                    <p className="text-sm text-muted-foreground">
                        Your local workspace,  at a glance
                    </p>
                </div>

                <div
                    role="status"
                    aria-live="polite"
                    className="flex items-center gap-2 text-sm text-muted-foreground"
                >
                    <Server aria-hidden="true" className="size-4 shrink-0" />
                    <span>{connectionLabel}</span>
                </div>
            </header>

            <HomeOverview
                activityCounter={activityCounter}
                startupCounter={startupCounter}
                onNavigate={onNavigate}
            />

            <section
                className="panel flex flex-col gap-4"
                aria-labelledby="service-heading"
            >

                <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="space-y-1">
                        <h2 id="service-heading">Local service</h2>
                        <p className="text-caption">
                            Connection and live update status.
                        </p>
                    </div>

                    <Button
                        type="button"
                        variant="outline"
                        disabled={checking || restarting}
                        onClick={onRefresh}
                    >
                        <RefreshCw
                        aria-hidden="true"
                        className={checking ? "animate-spin" : ""}
                        />

                        {checking 
                            ? "Checking..."
                            : connection.status === "failed"
                                ? "Retry Connection"
                                : "Refresh status"}
                    </Button>
                </div>

                <div className="flex items-center gap-2 text-sm">
                    <Activity aria-hidden="true" className="size-4 shrink-0" />
                    <span>Live updates: {eventsStatus}</span>
                </div>

                {connection.status === "failed" && (
                    <p role="alert" className="status-notice">
                        {connection.message}
                    </p>
                )}

                {eventsError && (
                    <p role="status" className="status-notice">
                        {eventsError}
                    </p>
                )}

                {eventsStatus === "disconnected" && (
                    <div className="flex flex-wrap items-center gap-3">
                        <Button
                            type="button"
                            variant="outline"
                            disabled={restarting}
                            onClick={onRecover}
                        >
                            {restarting ? "Recovering..." : "Recover local service"}    
                        </Button>

                        <p className="text-caption">
                            Restarts the backend service.
                        </p>
                    </div>
                )}

                {restartError && (
                    <p role="alert" className="status-notice">
                        {restartError}
                    </p>
                )}

                {connection.status === "connected" && (
                    <details className="border-t pt-3">
                        <summary className="cursor-pointer text-sm font-medium">
                            Connection details
                        </summary>

                        <dl className="mt-3 grid grid-cols-1 gap-1 text-sm sm:grid-cols-[auto_1fr] sm:gap-x-6 sm:gap-y-2">
                            <dt className="text-muted-foreground">Backend Status</dt>
                            <dd className="mb-2 wrap-break-word sm:mb-0">
                                {connection.health.status}
                            </dd>

                            <dt className="text-muted-foreground">Version</dt>
                            <dd className="mb-2 sm:mb-0">
                                {connection.health.version}
                            </dd>

                            <dt className="text-muted-foreground">API version</dt>
                            <dd className="mb-2 sm:mb-0">
                                {connection.health.api_version}
                            </dd>

                            <dt className="text-muted-foreground">Uptime when checked</dt>
                            <dd className="mb-2 sm:mb-0">
                                {Math.floor(connection.health.uptime_sec)} seconds
                            </dd>

                            <dt className="text-muted-foreground">AI mode</dt>
                            <dd>{connection.health.ai_mode}</dd>
                        </dl>
                    </details>
                )}

            </section>
        </div>
    );
}