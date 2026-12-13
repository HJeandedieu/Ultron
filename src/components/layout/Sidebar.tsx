import { Home, Activity, Settings, PanelLeft } from "lucide-react";
import ultronLogo from "@/assets/logos/ultron-logo-transparent-black.png";
import { Button } from "@/components/ui/button";
import type { PageId } from "@/lib/types";

type SidebarProps = {
  activePage: PageId;
  onNavigate: (page: PageId) => void;
  onCollapse: () => void;
};

const navigation = [
  { id: "home", label: "Home", icon: Home },
  { id: "activity", label: "Activity", icon: Activity },
] as const;

export default function Sidebar({
  activePage,
  onNavigate,
  onCollapse,
}: SidebarProps) {
  function itemClass(page: PageId) {
    return [
      "w-full justify-start gap-3",
      activePage === page
        ? "bg-sidebar-accent text-sidebar-accent-foreground"
        : "text-muted-foreground",
    ].join(" ");
  }

  return (
    <aside
      id="dashboard-sidebar"
      className="w-sidebar flex min-h-dvh shrink-0 flex-col border-r bg-sidebar text-sidebar-foreground"
    >
      <header className="flex h-16 shrink-0 items-center gap-2 px-3">
        <img
          src={ultronLogo}
          alt=""
          className="size-7 shrink-0 object-contain dark:invert"
        />

        <span className="flex-1 font-semibold">Ultron</span>

        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label="Collapse sidebar"
          onClick={onCollapse}
        >
          <PanelLeft aria-hidden="true" />
        </Button>
      </header>

      <nav
        aria-label="Sidebar navigation"
        className="flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-3"
      >
        <div>
          <p className="nav-group-label mb-2 px-2">Workspace</p>

          <div className="flex flex-col gap-1">
            {navigation.map(({ id, label, icon: Icon }) => (
              <Button
                key={id}
                type="button"
                variant="ghost"
                aria-current={activePage === id ? "page" : undefined}
                onClick={() => onNavigate(id)}
                className={itemClass(id)}
              >
                <Icon aria-hidden="true" />
                <span>{label}</span>
              </Button>
            ))}
          </div>
        </div>

        <div className="mt-auto border-t pt-3">
          <Button
            type="button"
            variant="ghost"
            aria-current={activePage === "settings" ? "page" : undefined}
            onClick={() => onNavigate("settings")}
            className={itemClass("settings")}
          >
            <Settings aria-hidden="true" />
            <span>Settings</span>
          </Button>
        </div>
      </nav>
    </aside>
  );
}
