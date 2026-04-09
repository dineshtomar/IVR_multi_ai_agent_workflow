"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { api, FlowResponse } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ArrowLeft, RefreshCw, Loader2, AlertCircle, Play, Rocket } from "lucide-react";
import { toast } from "sonner";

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

export default function FlowDetailPage() {
  const params = useParams();
  const flowId = params.id as string;
  
  const [flow, setFlow] = useState<FlowResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchFlow = async () => {
    try {
      setError(null);
      const data = await api.getFlow(flowId);
      setFlow(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to fetch flow");
      toast.error("Failed to fetch flow details");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (flowId) {
      fetchFlow();
    }
  }, [flowId]);

  // Poll for updates if flow is generating
  useEffect(() => {
    if (!flow || flow.status !== "generating") return;
    
    const interval = setInterval(() => {
      fetchFlow();
    }, 5000);

    return () => clearInterval(interval);
  }, [flow]);

  const handleSimulate = async () => {
    toast.info("Starting simulation...");
    try {
      await api.simulateFlow(flowId, { auto_generate_scenarios: true });
      toast.success("Simulation started!");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to start simulation");
    }
  };

  const handleDeploy = async () => {
    toast.info("Deployment feature coming soon...");
  };

  if (loading) {
    return (
      <div className="min-h-full bg-background">
        <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          <div className="flex h-64 items-center justify-center">
            <Loader2 className="h-8 w-8 animate-spin text-primary" />
          </div>
        </div>
      </div>
    );
  }

  if (error || !flow) {
    return (
      <div className="min-h-full bg-background">
        <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
          <Link
            href="/flows"
            className="mb-4 inline-flex items-center text-sm text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="mr-1 h-4 w-4" />
            Back to Flows
          </Link>
          <Card className="border-destructive/20">
            <CardContent className="flex flex-col items-center justify-center py-16">
              <AlertCircle className="mb-4 h-12 w-12 text-destructive" />
              <h2 className="mb-2 text-xl font-semibold text-foreground">
                Failed to load flow
              </h2>
              <p className="mb-4 text-sm text-muted-foreground">{error || "Flow not found"}</p>
              <Button onClick={fetchFlow} variant="outline">
                <RefreshCw className="mr-2 h-4 w-4" />
                Try Again
              </Button>
            </CardContent>
          </Card>
        </div>
      </div>
    );
  }

  const statusConfig = STATUS_CONFIG[flow.status] || {
    variant: "outline",
    label: flow.status,
  };

  return (
    <div className="min-h-full bg-background">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <Link
            href="/flows"
            className="mb-4 inline-flex items-center text-sm text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="mr-1 h-4 w-4" />
            Back to Flows
          </Link>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-3xl font-bold tracking-tight text-foreground">
                Flow Details
              </h1>
              <p className="mt-1 font-mono text-sm text-muted-foreground">
                {flow.flow_id}
              </p>
            </div>
            <div className="flex gap-2">
              <Button variant="outline" onClick={fetchFlow}>
                <RefreshCw className="mr-2 h-4 w-4" />
                Refresh
              </Button>
              <Button onClick={handleSimulate} disabled={flow.status === "generating"}>
                <Play className="mr-2 h-4 w-4" />
                Simulate
              </Button>
              <Button 
                onClick={handleDeploy} 
                disabled={flow.status !== "completed" && flow.status !== "deployed"}
              >
                <Rocket className="mr-2 h-4 w-4" />
                Deploy
              </Button>
            </div>
          </div>
        </div>

        {/* Status Overview */}
        <div className="mb-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Status</CardDescription>
            </CardHeader>
            <CardContent>
              <Badge variant={statusConfig.variant} className="text-sm">
                {statusConfig.label}
              </Badge>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Quality Score</CardDescription>
            </CardHeader>
            <CardContent>
              <span
                className={`text-2xl font-bold ${
                  flow.quality_score === null
                    ? "text-muted-foreground"
                    : flow.quality_score >= 80
                    ? "text-green-600 dark:text-green-400"
                    : flow.quality_score >= 60
                    ? "text-yellow-600 dark:text-yellow-400"
                    : "text-red-600 dark:text-red-400"
                }`}
              >
                {flow.quality_score !== null ? `${flow.quality_score}%` : "—"}
              </span>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Version</CardDescription>
            </CardHeader>
            <CardContent>
              <span className="text-2xl font-bold text-foreground">
                v{flow.version}
              </span>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="pb-2">
              <CardDescription>Flow ID</CardDescription>
            </CardHeader>
            <CardContent>
              <code className="rounded bg-muted px-2 py-1 text-xs font-mono">
                {flow.flow_id.slice(0, 8)}...{flow.flow_id.slice(-8)}
              </code>
            </CardContent>
          </Card>
        </div>

        {/* Flow Content */}
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Configuration</CardTitle>
            </CardHeader>
            <CardContent>
              <pre className="max-h-96 overflow-auto rounded-lg bg-muted p-4 text-xs">
                {JSON.stringify(flow.config, null, 2)}
              </pre>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Generation Metadata</CardTitle>
            </CardHeader>
            <CardContent>
              <pre className="max-h-96 overflow-auto rounded-lg bg-muted p-4 text-xs">
                {JSON.stringify(flow.generation_meta, null, 2)}
              </pre>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
