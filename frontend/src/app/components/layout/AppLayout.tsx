import { Link, useLocation, useNavigate } from "react-router";
import { Shield, Activity, Settings, LogOut } from "lucide-react";
import { cn } from "../ui/utils";
import { Button } from "../ui/button";
import { STRINGS, ARIA_LABELS } from "../../config/constants";

/**
 * WCAG 2.1 AA Compliant Navigation Layout
 *
 * Accessibility features:
 * - Skip to main content link for keyboard users
 * - ARIA landmarks (navigation, main)
 * - Focus visible states on all interactive elements
 * - Keyboard navigation support
 * - Semantic HTML structure
 */

interface NavItemProps {
  to: string;
  icon: React.ReactNode;
  label: string;
  current: boolean;
}

function NavItem({ to, icon, label, current }: NavItemProps) {
  return (
    <Link
      to={to}
      className={cn(
        "flex items-center gap-3 px-4 py-3 cyber-chamfer-sm transition-all border-2",
        "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2",
        current
          ? "bg-primary/10 border-primary text-primary"
          : "text-muted-foreground border-border hover:bg-muted hover:text-foreground hover:border-primary/50"
      )}
      aria-current={current ? "page" : undefined}
    >
      <span className="size-5" aria-hidden="true">
        {icon}
      </span>
      <span className="uppercase tracking-wide text-sm font-medium">{label}</span>
    </Link>
  );
}

interface AppLayoutProps {
  children: React.ReactNode;
}

export function AppLayout({ children }: AppLayoutProps) {
  const location = useLocation();
  const navigate = useNavigate();

  const isActive = (path: string) => {
    if (path === "/") {
      return location.pathname === "/";
    }
    return location.pathname.startsWith(path);
  };

  const handleLogout = () => {
    localStorage.removeItem("aciro_user");
    navigate("/login");
  };

  const user = JSON.parse(localStorage.getItem("aciro_user") || "{}");

  return (
    <div className="min-h-screen bg-background">
      {/* Skip to main content link for keyboard navigation */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:p-4 focus:bg-primary focus:text-primary-foreground focus:top-0 focus:left-0 cyber-chamfer-sm"
      >
        {STRINGS.SKIP_TO_CONTENT}
      </a>

      <div className="flex h-screen">
        {/* Sidebar Navigation */}
        <nav
          className="w-64 border-r border-border bg-card flex flex-col"
          aria-label={ARIA_LABELS.MAIN_NAVIGATION}
        >
          {/* Header */}
          <div className="p-6 border-b border-border">
            <div className="flex items-center gap-3">
              <Shield className="size-8 text-primary" aria-hidden="true" style={{ filter: 'drop-shadow(0 0 4px currentColor)' }} />
              <div>
                <h1 className="text-xl font-bold tracking-wide">{STRINGS.APP_NAME}</h1>
                <p className="text-xs text-muted-foreground font-mono mt-1">
                  {STRINGS.APP_TAGLINE}
                </p>
              </div>
            </div>
          </div>

          {/* User Info */}
          {user.username && (
            <div className="p-4 border-b border-border bg-muted/20">
              <p className="text-xs text-muted-foreground uppercase tracking-wider mb-1">Logged in as</p>
              <p className="font-mono font-bold text-sm">{user.username}</p>
              <p className="text-xs text-muted-foreground font-mono mt-1">
                Role: <span className="text-primary">{user.role}</span>
              </p>
            </div>
          )}

          {/* Navigation Links */}
          <div className="flex-1 p-4 space-y-2">
            <NavItem
              to="/"
              icon={<Activity />}
              label={STRINGS.NAV_THREAT_MAP}
              current={isActive("/")}
            />
            {user.role === "admin" && (
              <NavItem
                to="/admin"
                icon={<Settings />}
                label={STRINGS.NAV_ADMIN_PANEL}
                current={isActive("/admin")}
              />
            )}
          </div>

          {/* Footer */}
          <div className="p-4 border-t border-border">
            <Button
              variant="outline"
              className="w-full cyber-chamfer-sm mb-3"
              onClick={handleLogout}
            >
              <LogOut className="size-4 mr-2" />
              Logout
            </Button>
            <div className="text-xs text-muted-foreground font-mono">
              <p>{STRINGS.FOOTER_SPRINT}</p>
              <p className="mt-1">{STRINGS.FOOTER_WCAG}</p>
            </div>
          </div>
        </nav>

        {/* Main Content Area */}
        <main
          id="main-content"
          className="flex-1 overflow-auto"
          role="main"
          tabIndex={-1}
        >
          {children}
        </main>
      </div>
    </div>
  );
}
