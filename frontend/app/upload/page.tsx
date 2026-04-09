"use client";

import { useState, useCallback } from "react";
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
import { Label } from "@/components/ui/label";
import { api } from "@/lib/api";
import { Upload, FileText, CheckCircle, AlertCircle } from "lucide-react";

export default function UploadPage() {
  const [projectId, setProjectId] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [uploadStatus, setUploadStatus] = useState<
    "idle" | "success" | "error"
  >("idle");

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) {
        // Validate file type
        const allowedTypes = [
          "application/pdf",
          "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
          "text/plain",
        ];
        if (!allowedTypes.includes(file.type)) {
          toast.error(
            "Invalid file type. Please upload PDF, DOCX, or TXT files."
          );
          return;
        }
        // Validate file size (20MB)
        if (file.size > 20 * 1024 * 1024) {
          toast.error("File too large. Maximum size is 20MB.");
          return;
        }
        setSelectedFile(file);
        setUploadStatus("idle");
      }
    },
    []
  );

  const handleUpload = useCallback(
    async (e: React.FormEvent) => {
      e.preventDefault();

      if (!projectId.trim()) {
        toast.error("Please enter a project ID");
        return;
      }

      if (!selectedFile) {
        toast.error("Please select a file to upload");
        return;
      }

      setIsUploading(true);
      setUploadStatus("idle");

      try {
        const response = await api.uploadSOW(selectedFile, projectId);
        setUploadStatus("success");
        toast.success("Document uploaded successfully!", {
          description: `Document ID: ${response.document_id}`,
        });
        // Reset form
        setSelectedFile(null);
        setProjectId("");
        // Reset file input
        const fileInput = document.getElementById("file") as HTMLInputElement;
        if (fileInput) fileInput.value = "";
      } catch (error) {
        setUploadStatus("error");
        toast.error("Upload failed", {
          description:
            error instanceof Error ? error.message : "Unknown error occurred",
        });
      } finally {
        setIsUploading(false);
      }
    },
    [projectId, selectedFile]
  );

  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-8">
        <h1 className="text-3xl font-bold tracking-tight text-foreground">
          Upload SOW Document
        </h1>
        <p className="mt-2 text-muted-foreground">
          Upload a Statement of Work document to generate an IVR flow
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <FileText className="h-5 w-5" />
            Document Upload
          </CardTitle>
          <CardDescription>
            Supported formats: PDF, DOCX, TXT (max 20MB)
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleUpload} className="space-y-6">
            <div className="space-y-2">
              <Label htmlFor="projectId">Project ID</Label>
              <Input
                id="projectId"
                placeholder="Enter project ID (UUID format)"
                value={projectId}
                onChange={(e) => setProjectId(e.target.value)}
                required
              />
              <p className="text-xs text-muted-foreground">
                The project this document belongs to
              </p>
            </div>

            <div className="space-y-2">
              <Label htmlFor="file">Document File</Label>
              <div className="flex items-center gap-4">
                <Input
                  id="file"
                  type="file"
                  accept=".pdf,.docx,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain"
                  onChange={handleFileChange}
                  className="cursor-pointer"
                  required
                />
              </div>
              {selectedFile && (
                <div className="flex items-center gap-2 text-sm text-muted-foreground">
                  <CheckCircle className="h-4 w-4 text-green-500" />
                  <span>{selectedFile.name}</span>
                  <span className="text-xs">
                    ({(selectedFile.size / 1024).toFixed(1)} KB)
                  </span>
                </div>
              )}
            </div>

            {uploadStatus === "error" && (
              <div className="flex items-center gap-2 rounded-lg border border-destructive/20 bg-destructive/10 p-3 text-sm text-destructive">
                <AlertCircle className="h-4 w-4" />
                <span>Upload failed. Please try again.</span>
              </div>
            )}

            {uploadStatus === "success" && (
              <div className="flex items-center gap-2 rounded-lg border border-green-200 bg-green-50 p-3 text-sm text-green-800 dark:border-green-900 dark:bg-green-950 dark:text-green-200">
                <CheckCircle className="h-4 w-4" />
                <span>Document uploaded successfully!</span>
              </div>
            )}

            <Button
              type="submit"
              disabled={isUploading || !selectedFile}
              className="w-full"
            >
              {isUploading ? (
                <>
                  <div className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-background border-t-foreground" />
                  Uploading...
                </>
              ) : (
                <>
                  <Upload className="mr-2 h-4 w-4" />
                  Upload Document
                </>
              )}
            </Button>
          </form>
        </CardContent>
      </Card>

      <div className="mt-8 rounded-lg border bg-muted/50 p-4">
        <h3 className="mb-2 font-semibold">What happens next?</h3>
        <ul className="space-y-2 text-sm text-muted-foreground">
          <li className="flex items-start gap-2">
            <span className="mt-1 block h-1.5 w-1.5 rounded-full bg-primary" />
            The document is processed and analyzed for IVR requirements
          </li>
          <li className="flex items-start gap-2">
            <span className="mt-1 block h-1.5 w-1.5 rounded-full bg-primary" />
            A flow configuration is generated based on the document content
          </li>
          <li className="flex items-start gap-2">
            <span className="mt-1 block h-1.5 w-1.5 rounded-full bg-primary" />
            You can review, simulate, and deploy the generated flow
          </li>
        </ul>
      </div>
    </div>
  );
}
