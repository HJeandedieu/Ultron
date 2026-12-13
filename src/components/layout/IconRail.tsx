import { Activity, Home, Settings, PanelRight } from "lucide-react";
import ultronLogo from "@/assets/logos/ultron-logo-transparent-black.png";
import { Button } from "@/components/ui/button";
import { PageId } from "@/lib/types";

type IconRailProps = {
  activePage: PageId;
  onNavigate: (page: PageId) => void;
  collapsed: boolean;
  onExpand: () => void;
};

const navigation = [
  { id: "home", label: "Home", icon: Home },
  { id: "activity", label: "Activity", icon: Activity },
  { id: "settings", label: "Settings", icon: Settings },
] as const;

export default function IconRail({
  activePage,
  onNavigate,
  collapsed,
  onExpand,
}: IconRailProps) {
  return (
    <aside className="w-rail h-full shrink-0 border-r bg-sidebar">
      <nav
        aria-label="Main navigation"
        className="flex min-h-dvh flex-col items-center gap-2 overflow-y-auto py-3"
      >
        <img
          src={ultronLogo}
          alt="Ultron"
          className="mb-4 size-8 object-contain dark:invert"
        />

        {collapsed && (
          <Button
            type="button"
            variant="ghost"
            size="icon"
            aria-label="Expand sidebar"
            aria-controls="dashboard-sidebar"
            aria-expanded={false}
            title="Expand sidebar"
            onClick={onExpand}
          >
            <PanelRight aria-hidden="true" />
          </Button>
        )}

        {navigation.map(({ id, label, icon: Icon }) => (
          <Button
            key={id}
            type="button"
            variant="ghost"
            size="icon"
            aria-label={label}
            aria-current={activePage === id ? "page" : undefined}
            title={label}
            onClick={() => onNavigate(id)}
            className={[
              id === "settings" ? "mt-auto" : "",
              activePage === id
                ? "bg-sidebar-accent text-sidebar-accent-foreground"
                : "text-muted-foreground",
            ].join(" ")}
          >
            <Icon aria-hidden="true" />
          </Button>
        ))}
      </nav>
    </aside>
  );
}
