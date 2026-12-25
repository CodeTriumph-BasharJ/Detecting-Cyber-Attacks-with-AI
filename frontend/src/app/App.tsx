import { BrowserRouter, Routes, Route, Navigate } from "react-router";
import { Toaster } from "sonner";
import { AppLayout } from "./components/layout/AppLayout";
import ThreatMap from "./pages/ThreatMap";
import ReasoningDashboard from "./pages/ReasoningDashboard";
import AdminPanel from "./pages/AdminPanel";
import Login from "./pages/Login";

/**
 * ACIRO - AI-Powered Security Analyst Assistant
 * Sprint 1 Frontend Implementation
 *
 * Features:
 * - User authentication with Admin and Regular user roles
 * - Modular data layer for easy backend integration
 * - WCAG 2.1 AA compliant UI components
 * - Three main views: Threat Map, Reasoning Dashboard, Admin Panel
 * - Accessible navigation with keyboard support
 * - Monochrome tactical design
 */

// Protected Route Component
function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const user = localStorage.getItem("aciro_user");

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
}

// Admin Only Route Component
function AdminRoute({ children }: { children: React.ReactNode }) {
  const userStr = localStorage.getItem("aciro_user");

  if (!userStr) {
    return <Navigate to="/login" replace />;
  }

  const user = JSON.parse(userStr);

  if (user.role !== "admin") {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <AppLayout>
                <ThreatMap />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/reasoning/:id"
          element={
            <ProtectedRoute>
              <AppLayout>
                <ReasoningDashboard />
              </AppLayout>
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin"
          element={
            <AdminRoute>
              <AppLayout>
                <AdminPanel />
              </AppLayout>
            </AdminRoute>
          }
        />
      </Routes>
      <Toaster position="top-right" />
    </BrowserRouter>
  );
}