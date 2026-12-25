import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";
import { Button } from "../ui/button";

/**
 * Accessible Dark Mode Toggle
 *
 * WCAG 2.1 AA Compliance:
 * - Button has aria-label describing current state and action
 * - Focus visible indicator
 * - Keyboard accessible (Enter/Space)
 * - Visual icon + text label
 * - Persists preference to localStorage
 */

const STORAGE_KEY = "aciro-theme";
const THEME_DARK = "dark";
const THEME_LIGHT = "light";

export function ThemeToggle() {
  const [isDark, setIsDark] = useState(false);

  useEffect(() => {
    // Load saved theme preference or use system preference
    const savedTheme = localStorage.getItem(STORAGE_KEY);
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    const initialDark = savedTheme === THEME_DARK || (!savedTheme && prefersDark);

    setIsDark(initialDark);
    updateTheme(initialDark);
  }, []);

  const updateTheme = (dark: boolean) => {
    if (dark) {
      document.documentElement.classList.add(THEME_DARK);
    } else {
      document.documentElement.classList.remove(THEME_DARK);
    }
  };

  const toggleTheme = () => {
    const newDark = !isDark;
    setIsDark(newDark);
    updateTheme(newDark);
    localStorage.setItem(STORAGE_KEY, newDark ? THEME_DARK : THEME_LIGHT);
  };

  return (
    <Button
      variant="ghost"
      size="sm"
      onClick={toggleTheme}
      aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
      className="gap-2"
    >
      {isDark ? (
        <>
          <Sun className="size-4" aria-hidden="true" />
          <span className="sr-only sm:not-sr-only">Light</span>
        </>
      ) : (
        <>
          <Moon className="size-4" aria-hidden="true" />
          <span className="sr-only sm:not-sr-only">Dark</span>
        </>
      )}
    </Button>
  );
}
