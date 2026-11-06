import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import type { User, TokenResponse } from '../types';
import { api } from '../services/api';
import { clearAuthStorage, readAuthValue, storeAuth, updateStoredUser } from '../utils/authStorage';

interface AuthContextType {
  user: User | null;
  tokens: TokenResponse | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (email: string, password: string, rememberMe?: boolean) => Promise<void>;
  register: (data: { email: string; password: string; name: string; date_of_birth?: string; gender?: string; phone?: string }) => Promise<boolean>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  updateUser: (data: Partial<User>) => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [tokens, setTokens] = useState<TokenResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const isAuthenticated = !!user && !!tokens?.access_token;

  const refreshUser = useCallback(async () => {
    const userData = await api.getMe();
    setUser(userData);
    updateStoredUser(userData);
  }, []);

  const loadStoredAuth = useCallback(async () => {
    const storedAccessToken = readAuthValue('access_token');
    const storedRefreshToken = readAuthValue('refresh_token');
    const storedUser = readAuthValue('user');

    if (storedAccessToken && storedRefreshToken && storedUser) {
      try {
        setTokens({
          access_token: storedAccessToken,
          refresh_token: storedRefreshToken,
          token_type: 'bearer',
          expires_in: 900,
        });
        setUser(JSON.parse(storedUser));
        // Validate token by fetching the current user.
        await refreshUser();
      } catch (error) {
        console.error('Failed to load stored auth:', error);
        setUser(null);
        setTokens(null);
        clearAuthStorage();
      }
    }
    setIsLoading(false);
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string, rememberMe = false) => {
    const response = await api.login({ email, password, remember_me: rememberMe });
    const { user: userData, tokens: tokensData } = response;
    setUser(userData);
    setTokens(tokensData);
    storeAuth(tokensData, userData, rememberMe);
  }, []);

  const register = useCallback(async (data: { email: string; password: string; name: string; date_of_birth?: string; gender?: string; phone?: string }) => {
    const response = await api.register(data);
    const { user: userData, tokens: tokensData } = response;
    if (userData.is_verified) {
      setUser(userData);
      setTokens(tokensData);
      storeAuth(tokensData, userData, false);
      return true;
    }
    // The server intentionally does not create an authenticated session until
    // an email-verification link has been used.
    setUser(null);
    setTokens(null);
    clearAuthStorage();
    return false;
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.logout();
    } catch (error) {
      console.error('Logout error:', error);
    } finally {
      setUser(null);
      setTokens(null);
      clearAuthStorage();
    }
  }, []);

  const updateUser = useCallback(async (data: Partial<User>) => {
    const updatedUser = await api.updateProfile(data);
    setUser(updatedUser);
    updateStoredUser(updatedUser);
  }, []);

  useEffect(() => {
    loadStoredAuth();
  }, [loadStoredAuth]);

  return (
    <AuthContext.Provider value={{ user, tokens, isLoading, isAuthenticated, login, register, logout, refreshUser, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}