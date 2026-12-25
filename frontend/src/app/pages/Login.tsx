import { useState } from "react";
import { useNavigate } from "react-router";
import { Shield, User, Lock } from "lucide-react";
import { Card } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Button } from "../components/ui/button";
import { toast } from "sonner";

/**
 * Login Page - User Authentication
 *
 * Users:
 * - Admin: username="admin", password="admin123"
 * - Regular: username="user", password="user123"
 */

export default function Login() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);

    // Client-side auth until a backend login endpoint exists
    if (username === "admin" && password === "admin123") {
      localStorage.setItem("aciro_user", JSON.stringify({ username: "admin", role: "admin" }));
      toast.success("Welcome, Admin!");
      navigate("/");
    } else if (username === "user" && password === "user123") {
      localStorage.setItem("aciro_user", JSON.stringify({ username: "user", role: "regular" }));
      toast.success("Welcome, User!");
      navigate("/");
    } else {
      toast.error("Invalid username or password");
    }

    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-background flex items-center justify-center p-8">
      <Card className="w-full max-w-md p-8 cyber-chamfer border-2 border-border">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="inline-block relative mb-4">
            <Shield className="size-16 text-primary mx-auto" style={{ filter: 'drop-shadow(0 0 8px currentColor)' }} />
          </div>
          <h1 className="text-3xl font-black tracking-wide mb-2">ACIRO</h1>
          <p className="text-muted-foreground font-mono text-sm">AI Security Analyst</p>
        </div>

        {/* Login Form */}
        <form onSubmit={handleLogin} className="space-y-6">
          <div>
            <Label htmlFor="username" className="mb-2 block font-mono uppercase text-sm">
              <User className="inline size-4 mr-2" />
              Username
            </Label>
            <Input
              id="username"
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              className="cyber-chamfer-sm border border-border bg-input font-mono"
              placeholder="Enter username"
            />
          </div>

          <div>
            <Label htmlFor="password" className="mb-2 block font-mono uppercase text-sm">
              <Lock className="inline size-4 mr-2" />
              Password
            </Label>
            <Input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="cyber-chamfer-sm border border-border bg-input font-mono"
              placeholder="Enter password"
            />
          </div>

          <Button
            type="submit"
            disabled={loading}
            className="w-full cyber-chamfer-sm bg-primary hover:bg-primary/90 text-primary-foreground font-mono uppercase tracking-wider"
            style={{ boxShadow: 'var(--box-shadow-neon-sm)' }}
          >
            {loading ? "Authenticating..." : "Login"}
          </Button>
        </form>

        {/* Demo Credentials */}
        <div className="mt-8 p-4 bg-muted/20 cyber-chamfer-sm border border-border">
          <p className="text-xs font-bold text-primary mb-3 uppercase tracking-wide">Demo Credentials:</p>
          <div className="space-y-2 text-xs font-mono">
            <div className="flex justify-between">
              <span className="text-muted-foreground">Admin:</span>
              <span>admin / admin123</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted-foreground">User:</span>
              <span>user / user123</span>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
}
