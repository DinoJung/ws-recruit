'use client';

import useSWR from 'swr';
import { jobsApi } from '../lib/api';
import type { JobPosting } from '../types/api';

export function useJobs(id?: string) {
  const { data: jobs, error, isLoading, mutate } = useSWR<JobPosting[]>(
    id ? null : '/jobs/',
    jobsApi.list
  );

  const { data: job, error: jobError, isLoading: jobIsLoading, mutate: mutateJob } = useSWR<JobPosting>(
    id ? `/jobs/${id}` : null,
    () => jobsApi.get(id!)
  );

  const create = async (data: Partial<JobPosting>) => {
    const newJob = await jobsApi.create(data);
    await mutate();
    return newJob;
  };

  const update = async (id: string, data: Partial<JobPosting>) => {
    const updatedJob = await jobsApi.update(id, data);
    await mutate();
    return updatedJob;
  };

  const remove = async (id: string) => {
    await jobsApi.delete(id);
    await mutate();
  };

  return {
    jobs,
    job,
    isLoading: id ? jobIsLoading : isLoading,
    error: id ? jobError : error,
    create,
    update,
    remove,
    mutate: id ? mutateJob : mutate
  };
}
