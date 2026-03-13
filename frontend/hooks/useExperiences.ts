'use client';

import useSWR from 'swr';
import { experiencesApi } from '../lib/api';
import type { Experience } from '../types/api';

export function useExperiences() {
  const { data: experiences, error, isLoading, mutate } = useSWR<Experience[]>(
    '/experiences/',
    experiencesApi.list
  );

  const create = async (data: Partial<Experience>) => {
    const newExp = await experiencesApi.create(data);
    await mutate();
    return newExp;
  };

  const update = async (id: string, data: Partial<Experience>) => {
    const updatedExp = await experiencesApi.update(id, data);
    await mutate();
    return updatedExp;
  };

  const remove = async (id: string) => {
    await experiencesApi.delete(id);
    await mutate();
  };

  return {
    experiences,
    isLoading,
    error,
    create,
    update,
    remove
  };
}

export function useExperience(id: string) {
  const { data: experience, error, isLoading, mutate } = useSWR<Experience>(
    id ? `/experiences/${id}` : null,
    () => experiencesApi.get(id)
  );

  const update = async (data: Partial<Experience>) => {
    const updatedExp = await experiencesApi.update(id, data);
    await mutate();
    return updatedExp;
  };

  return {
    experience,
    isLoading,
    error,
    update
  };
}
