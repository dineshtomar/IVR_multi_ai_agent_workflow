"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { ArrowLeft, Loader2, Sparkles } from "lucide-react";
import { toast } from "sonner";

const FLOW_IDS_KEY = "ivr_flow_ids";

function addStoredFlowId(flowId: string): void {
  if (typeof window === "undefined") return;
  try {
    const existing = JSON.parse(localStorage.getItem(FLOW_IDS_KEY) || "[]");
    if (!existing.includes(flowId)) {
      localStorage.setItem(FLOW_IDS_KEY, JSON.stringify([...existing, flowId]));
    }
  } catch {
    // Ignore localStorage errors
  }
}

export default function NewFlowPage() {
  const router = useRouter();
  const [prompt, setPrompt] = useState("");
  const [projectId, setProjectId] = useState("demo-project");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!prompt.trim()) {
      toast.error("Please enter a prompt");
      return;
    }

    setLoading(true);
    try {
      const response = await api.generateFlow({
        project_id: projectId,
        source: "prompt",
        prompt: prompt.trim(),
        config: {
          languages: ["en"],
          telephony_provider: "twilio",
          enable_speech_input: true,
        },
      });

      // Store the flow ID for the list page
      addStoredFlowId(response.flow_id);

      toast.success("Flow generation started!");
      router.push(`/flows/${response.flow_id}`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : "Failed to create flow");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-full bg-background">
      <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <Link
            href="/flows"
            className="mb-4 inline-flex items-center text-sm text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="mr-1 h-4 w-4" />
            Back to Flows
          </Link>
          <h1 className="text-3xl font-bold tracking-tight text-foreground">
            Create New Flow
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Generate an IVR flow from a text description
          </p>
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-primary" />
              Generate from Prompt
            </CardTitle>
            <CardDescription>
              Describe your IVR flow in natural language and AI will generate it for you
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="space-y-2">
                <label
                  htmlFor="projectId"
                  className="text-sm font-medium text-foreground"
                >
                  Project ID
                </label>
                <Input
                  id="projectId"
                  value={projectId}
                  onChange={(e) => setProjectId(e.target.value)}
                  placeholder="Enter project ID"
                  required
                />
              </div>

              <div className="space-y-2">
                <label
                  htmlFor="prompt"
                  className="text-sm font-medium text-foreground"
                >
                  Flow Description
                </label>
                <Textarea
                  id="prompt"
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder="Describe your IVR flow... e.g., 'Create a customer support IVR with options for billing, technical support, and sales. Include business hours check and voicemail option.'"
                  rows={6}
                  required
                />
                <p className="text-xs text-muted-foreground">
                  Be as descriptive as possible about the menu options, conditions, and actions.
                </p>
              </div>

              <div className="flex gap-3">
                <Button type="submit" disabled={loading} className="min-w-[140px]">
                  {loading ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Generating...
                    </>
                  ) : (
                    <>
                      <Sparkles className="mr-2 h-4 w-4" />
                      Generate Flow
                    </>
                  )}
                </Button>
                <Link href="/flows">
                  <Button type="button" variant="outline" disabled={loading}>
                    Cancel
                  </Button>
                </Link>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
