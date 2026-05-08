import { createContext, useContext, useState, useCallback, type ReactNode } from 'react';
import { login as apiLogin, getMe } from '../api/client';
import type { UserOut } from '../api/types';

interface AuthContextValue {
  user: UserOut | null;
  login: (token: string) => Promise<void>;
  logout: () => void;
  fetchMe: () => Promise<void>;
  getToken: () => string | null;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserOut | null>(null);

  // Попытка восстановить сессию из localStorage при первом рендере
  const [, setInitialized] = useState(() => {
    const stored = localStorage.getItem('auth_token');
    if (stored) {
      // Загружаем пользователя асинхронно
      getMe()
        .then(setUser)
        .catch(() => {
          localStorage.removeItem('auth_token');
        });
    }
    return true;
  });
  void setInitialized;

  const fetchMe = useCallback(async () => {
    const data = await getMe();
    setUser(data);
  }, []);

  const login = useCallback(async (vimeToken: string) => {
    const { access_token } = await apiLogin(vimeToken);
    localStorage.setItem('auth_token', access_token);
    const userData = await getMe();
    setUser(userData);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem('auth_token');
    setUser(null);
  }, []);

  const getToken = useCallback(() => localStorage.getItem('auth_token'), []);

  return (
    <AuthContext.Provider value={{ user, login, logout, fetchMe, getToken }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
