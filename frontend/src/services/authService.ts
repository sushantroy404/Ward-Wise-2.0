import type { AuthTokenResponse, AuthUser, LoginCredentials } from '@/types/auth';
import {
  apiClient,
  clearStoredAccessToken,
  getStoredAccessToken,
  setStoredAccessToken,
} from './apiClient';

export const authService = {
  async login(credentials: LoginCredentials): Promise<AuthTokenResponse> {
    const response = await apiClient.post<AuthTokenResponse>(
      '/auth/login',
      credentials,
      { skipAuth: true },
    );
    setStoredAccessToken(response.access_token);
    return response;
  },

  async getCurrentUser(): Promise<AuthUser> {
    return apiClient.get<AuthUser>('/auth/me');
  },

  logout(): void {
    clearStoredAccessToken();
  },

  hasStoredToken(): boolean {
    return Boolean(getStoredAccessToken());
  },
};
