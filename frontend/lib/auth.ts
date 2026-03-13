export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export function setAccessToken(token: string): void {
  if (typeof window === "undefined") return;
  localStorage.setItem("access_token", token);
}

export function removeAccessToken(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem("access_token");
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("refresh_token");
}

export function setRefreshToken(token: string): void {
  if (typeof window === "undefined") return;
  localStorage.setItem("refresh_token", token);
}

export function removeRefreshToken(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem("refresh_token");
}

export function setTokens(access_token: string, refresh_token: string): void {
  setAccessToken(access_token);
  setRefreshToken(refresh_token);
}

export function removeTokens(): void {
  removeAccessToken();
  removeRefreshToken();
}

export function isAuthenticated(): boolean {
  return getAccessToken() !== null;
}
