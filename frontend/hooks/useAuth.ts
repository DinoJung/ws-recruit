'use client';

import useSWR from 'swr';
import { authApi } from '../lib/api';
import { setTokens, removeTokens } from '../lib/auth';

export function useAuth() {
  const { data: user, error, isLoading, mutate } = useSWR(
    '/auth/me',
    authApi.me,
    { shouldRetryOnError: false }
  );

  const login = async (data: Record<string, unknown>) => {
    const res = await authApi.login(data);
    setTokens(res.access_token, res.refresh_token);
    await mutate();
  };

  const register = async (data: Record<string, unknown>) => {
    await authApi.register(data);
    if (typeof data.email === 'string' && typeof data.password === 'string') {
      const loginData = { username: data.email, password: data.password };
      const tokens = await authApi.login(loginData);
      setTokens(tokens.access_token, tokens.refresh_token);
      await mutate();
    }
  };

  const logout = () => {
    removeTokens();
    mutate(undefined, { revalidate: false });
    if (typeof window !== 'undefined') {
      window.location.href = '/login';
    }
  };

  return {
    user,
    isLoading,
    isAuthenticated: !!user,
    login,
    register,
    logout,
    error
  };
}
