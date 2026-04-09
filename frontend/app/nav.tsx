"use client";

import Link from "next/link";
import { api } from "@/lib/api";
import { useEffect, useState } from "react";

export function Nav() {
  const [isHealthy, setIsHealthy] = useState<boolean | null>(null);
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    
    const checkHealth = async () => {
      try {
        const response = await api.health();
        setIsHealthy(response.status === "healthy" || response.status === "ok");
      } catch {
        setIsHealthy(false);
      }
    };

    checkHealth();
    const interval = setInterval(checkHealth, 30000);
    return () => clearInterval(interval);
  }, []);

  // Get status color based on health state
  const getStatusColor = () => {
    if (isHealthy === null) return "bg-yellow-500";
    return isHealthy ? "bg-green-500" : "bg-red-500";
  };

  // Get status title based on health state
  const getStatusTitle = () => {
    if (isHealthy === null) return "Checking...";
    return isHealthy ? "Connected" : "Disconnected";
  };

  return (
    <nav className="sticky top-0 z-50 bg-slate-900 text-white shadow-md">
      <div className="container mx-auto px-4">
        <div className="flex h-16 items-center justify-between">
          {/* Brand/Logo */}
          <Link href="/" className="text-xl font-bold hover:text-slate-300 transition-colors">
            IVR Platform
          </Link>

          {/* Navigation Links */}
          <div className="flex items-center gap-6">
            <Link
              href="/"
              className="text-sm font-medium hover:text-slate-300 transition-colors"
            >
              Dashboard
            </Link>
            <Link
              href="/flows"
              className="text-sm font-medium hover:text-slate-300 transition-colors"
            >
              Flows
            </Link>
            <Link
              href="/upload"
              className="text-sm font-medium hover:text-slate-300 transition-colors"
            >
              Upload
            </Link>
          </div>

          {/* Backend Connection Status - Only render after mount to avoid hydration mismatch */}
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-400">API</span>
            {mounted ? (
              <div
                className={`h-2.5 w-2.5 rounded-full ${getStatusColor()}`}
                title={getStatusTitle()}
              />
            ) : (
              <div className="h-2.5 w-2.5 rounded-full bg-gray-500" title="Loading..." />
            )}
          </div>
        </div>
      </div>
    </nav>
  );
}
