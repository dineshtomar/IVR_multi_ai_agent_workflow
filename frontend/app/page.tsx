"use client";

import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/tabs";
import { api, GenerateFlowRequest, FlowResponse } from "@/lib/api";
import {
  Plus,
  Upload,
  List,
  Activity,
  CheckCircle,
  Clock,
  AlertCircle,
  FileText,
  Phone,
  Settings,
  ArrowRight,
} from "lucide-react";

// Extended flow interface for the dashboard
interface FlowWithMeta extends FlowResponse {
  createdAt?: string;
  name?: string;
}

export default function Dashboard() {
  // Health check state
  const [backendStatus, setBackendStatus] = useState<"loading" | "online" | "offline">("loading");

  // Form states
  const [activeTab, setActiveTab] = useState("overview");
  const [isCreatingFlow, setIsCreatingFlow] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  
  // Create flow form state
  const [projectId, setProjectId] = useState("");
  const [prompt, setPrompt] = useState("");
  const [configJson, setConfigJson] = useState('{}');
  
  // Upload form state
  const [uploadProjectId, setUploadProjectId] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  // Flows list state
  const [flows, setFlows] = useState<FlowWithMeta[]>([]);
  const [isLoadingFlows, setIsLoadingFlows] = useState(false);

  // Check backend health on mount
  useEffect(() => {
    const checkHealth = async () => {
      try {
        const response = await api.health();
        setBackendStatus(response.status === "healthy" ? "online" : "offline");
      } catch {
        setBackendStatus("offline");
        toast.error("Backend is offline");
      }
    };
    checkHealth();
  }, []);

  // Load sample flows (in a real app, you'd have a list flows endpoint)
  const loadFlows = useCallback(async () => {
    setIsLoadingFlows(true);
    try {
      // Simulating fetching flows - in production this would be api.listFlows()
      // For now, we'll use mock data to demonstrate the UI
      const mockFlows: FlowWithMeta[] = [
        {
          flow_id: "flow-001",
          status: "active",
          quality_score: 95,
          version: 1,
          generation_meta: { source: "prompt" },
          config: { languages: ["en"] },
          createdAt: "2024-04-08T10:30:00Z",
          name: "Customer Support IVR",
        },
        {
          flow_id: "flow-002",
          status: "draft",
          quality_score: null,
          version: 2,
          generation_meta: { source: "document" },
          config: { languages: ["en", "es"] },
          createdAt: "2024-04-07T15:45:00Z",
          name: "Sales Inquiry Flow",
        },
        {
          flow_id: "flow-003",
          status: "error",
          quality_score: 45,
          version: 1,
          generation_meta: { source: "prompt" },
          config: { languages: ["en"] },
          createdAt: "2024-04-06T09:20:00Z",
          name: "Billing Support",
        },
        {
          flow_id: "flow-004",
          status: "processing",
          quality_score: null,
          version: 1,
          generation_meta: { source: "prompt" },
          config: {},
          createdAt: "2024-04-09T08:00:00Z",
          name: "Technical Support",
        },
      ];
      setFlows(mockFlows);
    } catch (error) {
      toast.error("Failed to load flows");
    } finally {
      setIsLoadingFlows(false);
    }
  }, []);

  useEffect(() => {
    loadFlows();
  }, [loadFlows]);

  // Handle create flow
  const handleCreateFlow = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!projectId || !prompt) {
      toast.error("Please fill in all required fields");
      return;
    }

    setIsCreatingFlow(true);
    try {
      let config;
      try {
        config = JSON.parse(configJson);
      } catch {
        toast.error("Invalid JSON in config field");
        setIsCreatingFlow(false);
        return;
      }

      const request: GenerateFlowRequest = {
        project_id: projectId,
        source: "prompt",
        prompt,
        config,
      };

      const response = await api.generateFlow(request);
      toast.success(`Flow created successfully! ID: ${response.flow_id}`);
      
      // Reset form
      setProjectId("");
      setPrompt("");
      setConfigJson("{}");
      setActiveTab("overview");
      loadFlows();
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Failed to create flow");
    } finally {
      setIsCreatingFlow(false);
    }
  };

  // Handle file upload
  const handleUploadSOW = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadProjectId || !selectedFile) {
      toast.error("Please provide a project ID and select a file");
      return;
    }

    setIsUploading(true);
    try {
      const response = await api.uploadSOW(selectedFile, uploadProjectId);
      toast.success(`Document uploaded! ID: ${response.document_id}`);
      
      // Reset form
      setUploadProjectId("");
      setSelectedFile(null);
      setActiveTab("overview");
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Failed to upload document");
    } finally {
      setIsUploading(false);
    }
  };

  // Get status badge variant
  const getStatusBadge = (status: string) => {
    switch (status) {
      case "active":
        return <Badge variant="default" className="bg-green-500">Active</Badge>;
      case "draft":
        return <Badge variant="secondary">Draft</Badge>;
      case "processing":
        return <Badge variant="outline" className="text-blue-500 border-blue-500">Processing</Badge>;
      case "error":
        return <Badge variant="destructive">Error</Badge>;
      default:
        return <Badge variant="outline">{status}</Badge>;
    }
  };

  // Format date
  const formatDate = (dateString?: string) => {
    if (!dateString) return "N/A";
    return new Date(dateString).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  return (
    <div className="min-h-full flex flex-col bg-background">
      {/* Header */}
      <header className="sticky top-0 z-50 w-full border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="container flex h-14 items-center justify-between">
          <div className="flex items-center gap-2">
            <Phone className="h-6 w-6 text-primary" />
            <span className="font-heading text-lg font-semibold">IVR Platform</span>
            {backendStatus === "online" && (
              <Badge variant="default" className="ml-2 bg-green-500 text-[10px]">
                <CheckCircle className="mr-1 h-3 w-3" />
                Online
              </Badge>
            )}
            {backendStatus === "offline" && (
              <Badge variant="destructive" className="ml-2 text-[10px]">
                <AlertCircle className="mr-1 h-3 w-3" />
                Offline
              </Badge>
            )}
          </div>
          <nav className="flex items-center gap-6">
            <Link href="/" className="text-sm font-medium text-foreground hover:text-primary">
              Home
            </Link>
            <Link href="/flows" className="text-sm font-medium text-muted-foreground hover:text-foreground">
              Flows
            </Link>
            <Link href="/?tab=upload" className="text-sm font-medium text-muted-foreground hover:text-foreground">
              Upload SOW
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero Section */}
      <section className="border-b bg-muted/50 py-12">
        <div className="container">
          <div className="flex flex-col items-start gap-4">
            <h1 className="font-heading text-3xl font-bold tracking-tight sm:text-4xl">
              AI-Powered IVR Flow Management
            </h1>
            <p className="max-w-2xl text-lg text-muted-foreground">
              Create, deploy, and manage intelligent voice response flows with ease. 
              Upload SOW documents or use natural language prompts to generate 
              production-ready IVR systems in minutes.
            </p>
          </div>
        </div>
      </section>

      {/* Main Content */}
      <main className="flex-1 container py-8">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="grid w-full max-w-md grid-cols-3">
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="create">Create Flow</TabsTrigger>
            <TabsTrigger value="upload">Upload SOW</TabsTrigger>
          </TabsList>

          {/* Overview Tab */}
          <TabsContent value="overview" className="space-y-6">
            {/* Quick Action Cards */}
            <div className="grid gap-4 md:grid-cols-3">
              <Card className="cursor-pointer transition-colors hover:bg-muted/50" onClick={() => setActiveTab("create")}>
                <CardHeader>
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                    <Plus className="h-5 w-5 text-primary" />
                  </div>
                  <CardTitle className="mt-4">Create New Flow</CardTitle>
                  <CardDescription>
                    Generate a new IVR flow using AI from a natural language prompt
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <Button variant="outline" className="w-full">
                    Get Started
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </Button>
                </CardContent>
              </Card>

              <Card className="cursor-pointer transition-colors hover:bg-muted/50" onClick={() => setActiveTab("upload")}>
                <CardHeader>
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-secondary">
                    <Upload className="h-5 w-5 text-secondary-foreground" />
                  </div>
                  <CardTitle className="mt-4">Upload SOW Document</CardTitle>
                  <CardDescription>
                    Upload a Statement of Work document to generate flows automatically
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <Button variant="outline" className="w-full">
                    Upload Document
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </Button>
                </CardContent>
              </Card>

              <Card className="cursor-pointer transition-colors hover:bg-muted/50">
                <CardHeader>
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-muted">
                    <List className="h-5 w-5 text-muted-foreground" />
                  </div>
                  <CardTitle className="mt-4">View All Flows</CardTitle>
                  <CardDescription>
                    Browse and manage all your IVR flows in one place
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <Link href="/flows">
                    <Button variant="outline" className="w-full">
                      View Flows
                      <ArrowRight className="ml-2 h-4 w-4" />
                    </Button>
                  </Link>
                </CardContent>
              </Card>
            </div>

            {/* Recent Flows */}
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <Activity className="h-5 w-5" />
                      Recent Flows
                    </CardTitle>
                    <CardDescription>Your most recently created or updated flows</CardDescription>
                  </div>
                  <Link href="/flows">
                    <Button variant="ghost" size="sm">
                      View All
                      <ArrowRight className="ml-2 h-4 w-4" />
                    </Button>
                  </Link>
                </div>
              </CardHeader>
              <CardContent>
                {isLoadingFlows ? (
                  <div className="flex items-center justify-center py-8">
                    <Clock className="h-6 w-6 animate-spin text-muted-foreground" />
                    <span className="ml-2 text-sm text-muted-foreground">Loading flows...</span>
                  </div>
                ) : flows.length === 0 ? (
                  <div className="flex flex-col items-center justify-center py-8 text-center">
                    <FileText className="h-12 w-12 text-muted-foreground" />
                    <h3 className="mt-4 font-medium">No flows yet</h3>
                    <p className="text-sm text-muted-foreground">
                      Create your first IVR flow to get started
                    </p>
                    <Button className="mt-4" onClick={() => setActiveTab("create")}>
                      Create Flow
                    </Button>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {flows.map((flow) => (
                      <div
                        key={flow.flow_id}
                        className="flex items-center justify-between rounded-lg border p-4 transition-colors hover:bg-muted/50"
                      >
                        <div className="flex items-start gap-4">
                          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                            <Phone className="h-5 w-5 text-primary" />
                          </div>
                          <div>
                            <h4 className="font-medium">{flow.name || flow.flow_id}</h4>
                            <p className="text-sm text-muted-foreground">
                              Created {formatDate(flow.createdAt)}
                            </p>
                            <div className="mt-1 flex items-center gap-2">
                              <span className="text-xs text-muted-foreground">
                                v{flow.version}
                              </span>
                              {flow.quality_score && (
                                <span className="text-xs text-muted-foreground">
                                  • Quality: {flow.quality_score}%
                                </span>
                              )}
                            </div>
                          </div>
                        </div>
                        <div className="flex items-center gap-4">
                          {getStatusBadge(flow.status)}
                          <Link href={`/flows/${flow.flow_id}`}>
                            <Button variant="ghost" size="sm">
                              View
                            </Button>
                          </Link>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* Create Flow Tab */}
          <TabsContent value="create">
            <Card className="max-w-2xl">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Plus className="h-5 w-5" />
                  Create New Flow
                </CardTitle>
                <CardDescription>
                  Describe your IVR flow requirements and our AI will generate a production-ready configuration
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleCreateFlow} className="space-y-4">
                  <div className="space-y-2">
                    <label htmlFor="projectId" className="text-sm font-medium">
                      Project ID <span className="text-destructive">*</span>
                    </label>
                    <Input
                      id="projectId"
                      placeholder="e.g., project-123"
                      value={projectId}
                      onChange={(e) => setProjectId(e.target.value)}
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <label htmlFor="prompt" className="text-sm font-medium">
                      Prompt <span className="text-destructive">*</span>
                    </label>
                    <Textarea
                      id="prompt"
                      placeholder="Describe your IVR flow. For example: Create a customer support IVR with options for billing, technical support, and sales. Include language selection at the beginning."
                      value={prompt}
                      onChange={(e) => setPrompt(e.target.value)}
                      rows={5}
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <label htmlFor="config" className="text-sm font-medium flex items-center gap-2">
                      <Settings className="h-4 w-4" />
                      Config Options (JSON)
                    </label>
                    <Textarea
                      id="config"
                      placeholder='{"languages": ["en"], "telephony_provider": "twilio"}'
                      value={configJson}
                      onChange={(e) => setConfigJson(e.target.value)}
                      rows={3}
                      className="font-mono text-sm"
                    />
                    <p className="text-xs text-muted-foreground">
                      Optional configuration options in JSON format
                    </p>
                  </div>

                  <div className="flex gap-2 pt-4">
                    <Button
                      type="submit"
                      disabled={isCreatingFlow || !projectId || !prompt}
                    >
                      {isCreatingFlow ? (
                        <>
                          <Clock className="mr-2 h-4 w-4 animate-spin" />
                          Creating...
                        </>
                      ) : (
                        <>
                          <Plus className="mr-2 h-4 w-4" />
                          Create Flow
                        </>
                      )}
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => setActiveTab("overview")}
                    >
                      Cancel
                    </Button>
                  </div>
                </form>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Upload SOW Tab */}
          <TabsContent value="upload">
            <Card className="max-w-2xl">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Upload className="h-5 w-5" />
                  Upload SOW Document
                </CardTitle>
                <CardDescription>
                  Upload a Statement of Work document to automatically generate an IVR flow
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleUploadSOW} className="space-y-4">
                  <div className="space-y-2">
                    <label htmlFor="uploadProjectId" className="text-sm font-medium">
                      Project ID <span className="text-destructive">*</span>
                    </label>
                    <Input
                      id="uploadProjectId"
                      placeholder="e.g., project-123"
                      value={uploadProjectId}
                      onChange={(e) => setUploadProjectId(e.target.value)}
                      required
                    />
                  </div>

                  <div className="space-y-2">
                    <label htmlFor="file" className="text-sm font-medium">
                      SOW Document <span className="text-destructive">*</span>
                    </label>
                    <div className="flex items-center gap-4">
                      <Input
                        id="file"
                        type="file"
                        accept=".pdf,.doc,.docx,.txt"
                        onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                        className="cursor-pointer"
                        required
                      />
                    </div>
                    <p className="text-xs text-muted-foreground">
                      Supported formats: PDF, DOC, DOCX, TXT
                    </p>
                  </div>

                  {selectedFile && (
                    <div className="rounded-lg border bg-muted p-3">
                      <div className="flex items-center gap-2">
                        <FileText className="h-4 w-4 text-muted-foreground" />
                        <span className="text-sm font-medium">{selectedFile.name}</span>
                        <span className="text-xs text-muted-foreground">
                          ({(selectedFile.size / 1024).toFixed(1)} KB)
                        </span>
                      </div>
                    </div>
                  )}

                  <div className="flex gap-2 pt-4">
                    <Button
                      type="submit"
                      disabled={isUploading || !uploadProjectId || !selectedFile}
                    >
                      {isUploading ? (
                        <>
                          <Clock className="mr-2 h-4 w-4 animate-spin" />
                          Uploading...
                        </>
                      ) : (
                        <>
                          <Upload className="mr-2 h-4 w-4" />
                          Upload Document
                        </>
                      )}
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => setActiveTab("overview")}
                    >
                      Cancel
                    </Button>
                  </div>
                </form>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>

      {/* Footer */}
      <footer className="border-t bg-muted/50 py-6">
        <div className="container flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            © 2024 IVR Platform. All rights reserved.
          </p>
          <div className="flex items-center gap-4">
            <span className="text-xs text-muted-foreground">
              Backend Status:
              {backendStatus === "online" && (
                <span className="ml-1 text-green-500">Connected</span>
              )}
              {backendStatus === "offline" && (
                <span className="ml-1 text-destructive">Disconnected</span>
              )}
              {backendStatus === "loading" && (
                <span className="ml-1 text-muted-foreground">Checking...</span>
              )}
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
}
