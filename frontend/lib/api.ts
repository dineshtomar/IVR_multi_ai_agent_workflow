const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

// Default timeout in milliseconds
const DEFAULT_TIMEOUT = 30000;

// Custom error class for API errors
export class ApiError extends Error {
  constructor(
    message: string,
    public status: number,
    public data?: unknown,
    public endpoint?: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

// Timeout helper
function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T> {
  return new Promise((resolve, reject) => {
    const timeoutId = setTimeout(() => {
      reject(new ApiError(`Request timed out after ${ms}ms`, 408, undefined));
    }, ms);

    promise
      .then(resolve)
      .catch(reject)
      .finally(() => clearTimeout(timeoutId));
  });
}

// Logging helper for development
function logRequest(method: string, endpoint: string, body?: unknown) {
  if (process.env.NODE_ENV === "development") {
    console.log(`[API Request] ${method} ${endpoint}`, body ? { body } : "");
  }
}

function logResponse<T>(method: string, endpoint: string, data: T) {
  if (process.env.NODE_ENV === "development") {
    console.log(`[API Response] ${method} ${endpoint}`, { data });
  }
}

function logError(method: string, endpoint: string, error: unknown) {
  if (process.env.NODE_ENV === "development") {
    console.log(`[API Error] ${method} ${endpoint}`, { error });
  }
}

// Types
export interface FlowGenerationConfig {
  languages?: string[];
  telephony_provider?: "twilio" | "exotel" | "generic";
  max_menu_depth?: number;
  enable_speech_input?: boolean;
  webhook_base_url?: string;
}

export interface GenerateFlowRequest {
  project_id: string;
  source: "document" | "prompt";
  document_id?: string | null;
  prompt?: string | null;
  config?: FlowGenerationConfig;
}

export interface GenerateFlowResponse {
  flow_id: string;
  task_id: string;
  status: string;
  estimated_completion_sec: number;
  poll_url: string;
}

export interface FlowResponse {
  flow_id: string;
  status: string;
  quality_score: number | null;
  version: number;
  generation_meta: Record<string, unknown>;
  config: Record<string, unknown>;
}

export interface DeployRequest {
  provider: "twilio" | "exotel";
  credentials_id: string;
  phone_number: string;
  environment?: "staging" | "production";
}

export interface DeployResponse {
  provider: string;
  phone_number: string;
  webhook_url: string;
  external_flow_id: string;
  status: string;
}

export interface SimulationScenario {
  name: string;
  inputs: string[];
  expected_outcome?: string;
}

export interface SimulateRequest {
  scenarios?: SimulationScenario[] | null;
  auto_generate_scenarios?: boolean;
  num_auto_scenarios?: number;
}

export interface SimulateResponse {
  simulation_task_id: string;
  status: string;
}

export interface UploadSOWResponse {
  document_id: string;
  status: string;
  message: string;
}

export interface HealthResponse {
  status: string;
  version: string;
}

// Fetch wrapper with error handling and timeout
async function fetchApi<T>(
  endpoint: string,
  options?: RequestInit & { timeout?: number }
): Promise<T> {
  const url = `${API_BASE_URL}${endpoint}`;
  const method = options?.method || "GET";
  const timeout = options?.timeout || DEFAULT_TIMEOUT;

  logRequest(method, endpoint, options?.body);

  try {
    const fetchPromise = fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...options?.headers,
      },
    });

    const response = await withTimeout(fetchPromise, timeout);

    if (!response.ok) {
      let errorData: { detail?: string; [key: string]: unknown } = {};
      try {
        errorData = await response.json();
      } catch {
        errorData = { detail: response.statusText || "Unknown error" };
      }
      
      const errorMessage = errorData.detail || `HTTP ${response.status}: ${response.statusText}`;
      throw new ApiError(errorMessage, response.status, errorData, endpoint);
    }

    const data = await response.json();
    logResponse(method, endpoint, data);
    return data as T;
  } catch (error) {
    logError(method, endpoint, error);
    
    // Re-throw ApiError instances
    if (error instanceof ApiError) {
      throw error;
    }
    
    // Handle network errors
    if (error instanceof TypeError && error.message.includes("fetch")) {
      throw new ApiError(
        "Network error: Unable to connect to the server. Please check your connection.",
        0,
        undefined,
        endpoint
      );
    }
    
    // Handle other errors
    throw new ApiError(
      error instanceof Error ? error.message : "An unexpected error occurred",
      500,
      undefined,
      endpoint
    );
  }
}

// API client
export const api = {
  // Health check
  health: () => fetchApi<HealthResponse>("/health"),

  // Flows
  generateFlow: (data: GenerateFlowRequest, timeout?: number) =>
    fetchApi<GenerateFlowResponse>("/flows/generate", {
      method: "POST",
      body: JSON.stringify(data),
      timeout,
    }),

  getFlow: (flowId: string, timeout?: number) =>
    fetchApi<FlowResponse>(`/flows/${flowId}`, { timeout }),

  simulateFlow: (flowId: string, data: SimulateRequest, timeout?: number) =>
    fetchApi<SimulateResponse>(`/flows/${flowId}/simulate`, {
      method: "POST",
      body: JSON.stringify(data),
      timeout,
    }),

  deployFlow: (flowId: string, data: DeployRequest, timeout?: number) =>
    fetchApi<DeployResponse>(`/flows/${flowId}/deploy`, {
      method: "POST",
      body: JSON.stringify(data),
      timeout,
    }),

  // SOW Upload
  uploadSOW: (file: File, projectId: string, timeout?: number): Promise<UploadSOWResponse> => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("project_id", projectId);

    const endpoint = "/sow/upload";
    const method = "POST";
    const requestTimeout = timeout || DEFAULT_TIMEOUT;

    logRequest(method, endpoint, { fileName: file.name, projectId });

    const fetchPromise = fetch(`${API_BASE_URL}${endpoint}`, {
      method,
      body: formData,
    });

    return withTimeout(fetchPromise, requestTimeout)
      .then(async (response) => {
        if (!response.ok) {
          let errorData: { detail?: string; [key: string]: unknown } = {};
          try {
            errorData = await response.json();
          } catch {
            errorData = { detail: response.statusText || "Unknown error" };
          }
          const errorMessage = errorData.detail || `HTTP ${response.status}: ${response.statusText}`;
          throw new ApiError(errorMessage, response.status, errorData, endpoint);
        }
        const data = await response.json() as UploadSOWResponse;
        logResponse(method, endpoint, data);
        return data;
      })
      .catch((error) => {
        logError(method, endpoint, error);
        
        if (error instanceof ApiError) {
          throw error;
        }
        
        if (error instanceof TypeError && error.message.includes("fetch")) {
          throw new ApiError(
            "Network error: Unable to connect to the server. Please check your connection.",
            0,
            undefined,
            endpoint
          );
        }
        
        throw new ApiError(
          error instanceof Error ? error.message : "An unexpected error occurred",
          500,
          undefined,
          endpoint
        );
      });
  },
};
