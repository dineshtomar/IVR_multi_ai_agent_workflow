"use client";

import { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { api, FlowResponse } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Plus, Eye, RefreshCw, AlertCircle, Inbox } from "lucide-react";

interface FlowWithMeta extends FlowResponse {
  createdAt: string;
  isMock?: boolean;
}

const FLOW_IDS_KEY = "ivr_flow_ids";

const STATUS_CONFIG: Record<
  string,
  { variant: "default" | "secondary" | "destructive" | "outline"; label: string }
> = {
  generating: { variant: "secondary", label: "Generating" },
  completed: { variant: "default", label: "Completed" },
  failed: { variant: "destructive", label: "Failed" },
  deployed: { variant: "default", label: "Deployed" },
  pending: { variant: "outline", label: "Pending" },
};

function truncateId(id: string, length: number = 8): string {
  if (id.length <= length * 2 + 3) return id;
  return `${id.slice(0, length)}...${id.slice(-length)}`;
}

function formatDate(dateString?: string): string {
  if (!dateString) return "N/A";
  const date = new Date(dateString);
  return date.toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getStoredFlowIds(): string[] {
  if (typeof window === "undefined") return [];
  try {
    const stored = localStorage.getItem(FLOW_IDS_KEY);
    return stored ? JSON.parse(stored) : [];
  } catch {
    return [];
  }
}

function addStoredFlowId(flowId: string): void {
  if (typeof window === "undefined") return;
  try {
    const existing = getStoredFlowIds();
    if (!existing.includes(flowId)) {
      localStorage.setItem(FLOW_IDS_KEY, JSON.stringify([...existing, flowId]));
    }
  } catch {
    // Ignore localStorage errors
  }
}

// Mock data for demonstration when no flows exist
const MOCK_FLOWS: FlowWithMeta[] = [
  {
    flow_id: "flow-001-a7f3d9e2",
    status: "deployed",
    quality_score: 92,
    version: 3,
    generation_meta: {},
    config: {},
    createdAt: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString(),
    isMock: true,
  },
  {
    flow_id: "flow-002-b8e4c1a5",
    status: "completed",
    quality_score: 87,
    version: 2,
    generation_meta: {},
    config: {},
    createdAt: new Date(Date.now() - 3 * 24 * 60 * 60 * 1000).toISOString(),
    isMock: true,
  },
  {
    flow_id: "flow-003-c9f5d2b6",
    status: "generating",
    quality_score: null,
    version: 1,
    generation_meta: {},
    config: {},
    createdAt: new Date(Date.now() - 5 * 60 * 1000).toISOString(),
    isMock: true,
  },
  {
    flow_id: "flow-004-d0a6e3c7",
    status: "failed",
    quality_score: 45,
    version: 1,
    generation_meta: {},
    config: {},
    createdAt: new Date(Date.now() - 1 * 24 * 60 * 60 * 1000).toISOString(),
    isMock: true,
  },
];

export default function FlowsPage() {
  const [flows, setFlows] = useState<FlowWithMeta[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showMockData, setShowMockData] = useState(false);
  const [lastRefreshed, setLastRefreshed] = useState<Date>(new Date());

  const fetchFlows = useCallback(async () => {
    const flowIds = getStoredFlowIds();
    
    if (flowIds.length === 0) {
      setFlows([]);
      setLoading(false);
      setLastRefreshed(new Date());
      return;
    }

    try {
      setError(null);
      const flowPromises = flowIds.map(async (id) => {
        try {
          const flow = await api.getFlow(id);
          return { ...flow, createdAt: new Date().toISOString() };
        } catch (err) {
          console.error(`Failed to fetch flow ${id}:`, err);
          return null;
        }
      });

      const results = await Promise.all(flowPromises);
      const validFlows = results.filter((f): f is FlowWithMeta => f !== null);
      
      // Sort by created date (newest first)
      validFlows.sort((a, b) => {
        const dateA = a.createdAt ? new Date(a.createdAt).getTime() : 0;
        const dateB = b.createdAt ? new Date(b.createdAt).getTime() : 0;
        return dateB - dateA;
      });

      setFlows(validFlows);
      setLastRefreshed(new Date());
    } catch (err) {
      setError("Failed to fetch flows. Please try again.");
    } finally {
      setLoading(false);
    }
  }, []);

  // Initial fetch
  useEffect(() => {
    fetchFlows();
  }, [fetchFlows]);

  // Polling every 10 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      if (!showMockData) {
        fetchFlows();
      }
    }, 10000);

    return () => clearInterval(interval);
  }, [fetchFlows, showMockData]);

  const handleShowMockData = () => {
    setShowMockData(true);
    setFlows(MOCK_FLOWS);
  };

  const handleHideMockData = () => {
    setShowMockData(false);
    fetchFlows();
  };

  const displayFlows = showMockData ? MOCK_FLOWS : flows;
  const hasFlows = displayFlows.length > 0;

  return (
    <div className="min-h-full bg-background">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h1 className="text-3xl font-bold tracking-tight text-foreground">
              IVR Flows
            </h1>
            <p className="mt-1 text-sm text-muted-foreground">
              Manage and monitor your interactive voice response flows
            </p>
          </div>
          <Link href="/flows/new">
            <Button>
              <Plus className="mr-2 h-4 w-4" />
              Create New Flow
            </Button>
          </Link>
        </div>

        {/* Error Alert */}
        {error && (
          <div className="mb-6 flex items-center gap-3 rounded-lg border border-destructive/20 bg-destructive/10 p-4 text-destructive">
            <AlertCircle className="h-5 w-5 shrink-0" />
            <p className="text-sm">{error}</p>
          </div>
        )}

        {/* Mock Data Notice */}
        {showMockData && (
          <div className="mb-6 flex items-center justify-between rounded-lg border border-yellow-200 bg-yellow-50 p-4 text-yellow-800 dark:border-yellow-900 dark:bg-yellow-950 dark:text-yellow-200">
            <p className="text-sm">
              Showing mock data for demonstration purposes. No real flows exist yet.
            </p>
            <Button
              variant="outline"
              size="sm"
              onClick={handleHideMockData}
              className="border-yellow-300 hover:bg-yellow-100 dark:border-yellow-800 dark:hover:bg-yellow-900"
            >
              Hide Mock Data
            </Button>
          </div>
        )}

        {/* Refresh Status */}
        {!showMockData && (
          <div className="mb-6 flex items-center justify-between">
            <p className="text-xs text-muted-foreground">
              Last refreshed: {formatDate(lastRefreshed.toISOString())}
            </p>
            <Button
              variant="ghost"
              size="sm"
              onClick={fetchFlows}
              disabled={loading}
              className="h-8 gap-1.5"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </Button>
          </div>
        )}

        {/* Empty State */}
        {!loading && !hasFlows && !showMockData && (
          <Card className="border-dashed">
            <CardContent className="flex flex-col items-center justify-center py-16">
              <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-full bg-muted">
                <Inbox className="h-6 w-6 text-muted-foreground" />
              </div>
              <h3 className="mb-2 text-lg font-semibold text-foreground">
                No flows yet
              </h3>
              <p className="mb-6 max-w-sm text-center text-sm text-muted-foreground">
                Get started by creating your first IVR flow. You can generate flows
                from documents or prompts.
              </p>
              <div className="flex gap-3">
                <Link href="/flows/new">
                  <Button>
                    <Plus className="mr-2 h-4 w-4" />
                    Create Flow
                  </Button>
                </Link>
                <Button variant="outline" onClick={handleShowMockData}>
                  View Demo Data
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Flows Table */}
        {(hasFlows || loading) && (
          <Card>
            <CardHeader className="pb-4">
              <CardTitle className="text-lg">All Flows</CardTitle>
            </CardHeader>
            <CardContent className="p-0">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b bg-muted/50">
                      <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground">
                        Flow ID
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground">
                        Status
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground">
                        Quality Score
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground">
                        Version
                      </th>
                      <th className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wider text-muted-foreground">
                        Created
                      </th>
                      <th className="px-4 py-3 text-right text-xs font-medium uppercase tracking-wider text-muted-foreground">
                        Actions
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y">
                    {loading && displayFlows.length === 0 ? (
                      // Loading skeleton
                      Array.from({ length: 3 }).map((_, i) => (
                        <tr key={i}>
                          <td className="px-4 py-4">
                            <div className="h-4 w-24 animate-pulse rounded bg-muted" />
                          </td>
                          <td className="px-4 py-4">
                            <div className="h-5 w-20 animate-pulse rounded bg-muted" />
                          </td>
                          <td className="px-4 py-4">
                            <div className="h-4 w-16 animate-pulse rounded bg-muted" />
                          </td>
                          <td className="px-4 py-4">
                            <div className="h-4 w-8 animate-pulse rounded bg-muted" />
                          </td>
                          <td className="px-4 py-4">
                            <div className="h-4 w-28 animate-pulse rounded bg-muted" />
                          </td>
                          <td className="px-4 py-4 text-right">
                            <div className="inline-block h-8 w-16 animate-pulse rounded bg-muted" />
                          </td>
                        </tr>
                      ))
                    ) : (
                      displayFlows.map((flow) => {
                        const statusConfig = STATUS_CONFIG[flow.status] || {
                          variant: "outline",
                          label: flow.status,
                        };
                        return (
                          <tr
                            key={flow.flow_id}
                            className="transition-colors hover:bg-muted/30"
                          >
                            <td className="px-4 py-4">
                              <div className="flex items-center gap-2">
                                <code className="rounded bg-muted px-2 py-1 text-xs font-mono text-muted-foreground">
                                  {truncateId(flow.flow_id)}
                                </code>
                                {flow.isMock && (
                                  <Badge variant="outline" className="text-[10px]">
                                    Demo
                                  </Badge>
                                )}
                              </div>
                            </td>
                            <td className="px-4 py-4">
                              <Badge variant={statusConfig.variant}>
                                {statusConfig.label}
                              </Badge>
                            </td>
                            <td className="px-4 py-4">
                              {flow.quality_score !== null ? (
                                <span
                                  className={`text-sm font-medium ${
                                    flow.quality_score >= 80
                                      ? "text-green-600 dark:text-green-400"
                                      : flow.quality_score >= 60
                                      ? "text-yellow-600 dark:text-yellow-400"
                                      : "text-red-600 dark:text-red-400"
                                  }`}
                                >
                                  {flow.quality_score}%
                                </span>
                              ) : (
                                <span className="text-sm text-muted-foreground">
                                  —
                                </span>
                              )}
                            </td>
                            <td className="px-4 py-4">
                              <span className="text-sm text-foreground">
                                v{flow.version}
                              </span>
                            </td>
                            <td className="px-4 py-4">
                              <span className="text-sm text-muted-foreground">
                                {formatDate(flow.createdAt)}
                              </span>
                            </td>
                            <td className="px-4 py-4 text-right">
                              <Link href={`/flows/${flow.flow_id}`}>
                                <Button variant="ghost" size="sm">
                                  <Eye className="mr-1.5 h-4 w-4" />
                                  View
                                </Button>
                              </Link>
                            </td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
