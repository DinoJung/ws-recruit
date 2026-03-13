import axios from "axios";
import type { 
  User, 
  TokenResponse, 
  Experience, 
  JobPosting, 
  Generation, 
  GenerationRequest 
} from "../types/api";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const apiClient = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

export const authApi = {
  register: async (data: Record<string, unknown>) => {
    const res = await apiClient.post<User>('/auth/register', data);
    return res.data;
  },
  login: async (data: Record<string, unknown>) => {
    const res = await apiClient.post<TokenResponse>('/auth/login', data, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded'
      }
    });
    return res.data;
  },
  refresh: async (token: string) => {
    const res = await apiClient.post<TokenResponse>('/auth/refresh', { refresh_token: token });
    return res.data;
  },
  me: async () => {
    const res = await apiClient.get<User>('/auth/me');
    return res.data;
  }
};

export const experiencesApi = {
  list: async () => {
    const res = await apiClient.get<Experience[]>('/experiences/');
    return res.data;
  },
  create: async (data: Partial<Experience>) => {
    const res = await apiClient.post<Experience>('/experiences/', data);
    return res.data;
  },
  get: async (id: string) => {
    const res = await apiClient.get<Experience>(`/experiences/${id}`);
    return res.data;
  },
  update: async (id: string, data: Partial<Experience>) => {
    const res = await apiClient.put<Experience>(`/experiences/${id}`, data);
    return res.data;
  },
  delete: async (id: string) => {
    await apiClient.delete(`/experiences/${id}`);
  }
};

export const jobsApi = {
  list: async () => {
    const res = await apiClient.get<JobPosting[]>('/jobs/');
    return res.data;
  },
  create: async (data: Partial<JobPosting>) => {
    const res = await apiClient.post<JobPosting>('/jobs/', data);
    return res.data;
  },
  get: async (id: string) => {
    const res = await apiClient.get<JobPosting>(`/jobs/${id}`);
    return res.data;
  },
  update: async (id: string, data: Partial<JobPosting>) => {
    const res = await apiClient.put<JobPosting>(`/jobs/${id}`, data);
    return res.data;
  },
  delete: async (id: string) => {
    await apiClient.delete(`/jobs/${id}`);
  }
};

export const generationApi = {
  list: async () => {
    const res = await apiClient.get<Generation[]>('/generations/');
    return res.data;
  },
  create: async (data: GenerationRequest) => {
    const res = await apiClient.post<Generation>('/generations/', data);
    return res.data;
  },
  get: async (id: string) => {
    const res = await apiClient.get<Generation>(`/generations/${id}`);
    return res.data;
  },
  delete: async (id: string) => {
    await apiClient.delete(`/generations/${id}`);
  }
};

