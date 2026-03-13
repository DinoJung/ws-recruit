'use client';

import useSWR from 'swr';
import { generationApi } from '../lib/api';
import type { Generation, GenerationRequest } from '../types/api';

export function useGeneration(generationId?: string | null) {
  const { data: generation, error, mutate } = useSWR<Generation>(
    generationId ? `/generations/${generationId}` : null,
    () => generationApi.get(generationId!),
    {
      refreshInterval: (data) => {
        if (data && (data.status === 'pending' || data.status === 'processing')) {
          return 2000; // Poll every 2 seconds
        }
        return 0; // Stop polling
      }
    }
  );

  const { data: list, error: listError, mutate: mutateList } = useSWR<Generation[]>(
    generationId === undefined ? '/generations/' : null,
    generationApi.list
  );

  const createGeneration = async (request: GenerationRequest) => {
    return await generationApi.create(request);
  };

  const isPolling = generation?.status === 'pending' || generation?.status === 'processing';

  return {
    createGeneration,
    generation,
    list,
    isPolling,
    error: error || listError,
    mutate,
    mutateList
  };
}
