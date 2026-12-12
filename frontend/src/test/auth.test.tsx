import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import App from '@/app/App';
import type { AuthUser } from '@/types/auth';

function makeUser(overrides: Partial<AuthUser> = {}): AuthUser {
  return {
    id: 'user-1',
    email: 'user@wardwise.np',
    username: 'warduser',
    full_name: 'Ward User',
    role: 'citizen',
    is_active: true,
    is_verified: true,
    created_at: '2026-01-01T00:00:00Z',
    updated_at: '2026-01-01T00:00:00Z',
    ...overrides,
  };
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('Frontend Authentication & Admin Route Protection', () => {
  const fetchMock = vi.fn<typeof fetch>();

  beforeEach(() => {
    window.localStorage.clear();
    window.history.pushState({}, '', '/');
    fetchMock.mockReset();
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('supports successful login and redirects admin user to /admin', async () => {
    const adminUser = makeUser({
      id: 'admin-1',
      username: 'official1',
      full_name: 'Ward Official',
      role: 'ward_official',
    });

    fetchMock.mockResolvedValueOnce(
      jsonResponse({
        access_token: 'jwt-token-123',
        token_type: 'bearer',
        user: adminUser,
      }),
    );

    window.history.pushState({}, '', '/login');
    render(<App />);

    fireEvent.change(screen.getByLabelText(/email or username/i), {
      target: { value: 'official1' },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'secret123' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByText(/administrative overview/i)).toBeInTheDocument();
    });
    expect(window.localStorage.getItem('wardwise.auth.token')).toBe('jwt-token-123');
  });

  it('displays error message on failed login and does not store token', async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse({ detail: 'Incorrect username or password' }, 401),
    );

    window.history.pushState({}, '', '/login');
    render(<App />);

    fireEvent.change(screen.getByLabelText(/email or username/i), {
      target: { value: 'baduser' },
    });
    fireEvent.change(screen.getByLabelText(/password/i), {
      target: { value: 'wrongpass' },
    });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/incorrect username or password/i);
    });
    expect(window.localStorage.getItem('wardwise.auth.token')).toBeNull();
  });

  it('retrieves current user on startup when token is stored', async () => {
    const citizen = makeUser({ full_name: 'Sita Gurung', role: 'citizen' });
    window.localStorage.setItem('wardwise.auth.token', 'valid-token');
    fetchMock.mockResolvedValueOnce(jsonResponse(citizen));

    window.history.pushState({}, '', '/login');
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Sita Gurung')).toBeInTheDocument();
    });
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/auth/me',
      expect.objectContaining({
        method: 'GET',
        headers: expect.objectContaining({
          Authorization: 'Bearer valid-token',
        }),
      }),
    );
  });

  it('clears expired or invalid token and redirects /admin to /login', async () => {
    window.localStorage.setItem('wardwise.auth.token', 'expired-token');
    fetchMock.mockResolvedValueOnce(jsonResponse({ detail: 'Could not validate credentials' }, 401));

    window.history.pushState({}, '', '/admin');
    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /sign in to wardwise/i })).toBeInTheDocument();
    });
    expect(window.localStorage.getItem('wardwise.auth.token')).toBeNull();
  });

  it('logs out and clears stored token', async () => {
    const adminUser = makeUser({ full_name: 'Municipality Admin', role: 'municipality_admin' });
    window.localStorage.setItem('wardwise.auth.token', 'admin-token');
    fetchMock.mockResolvedValueOnce(jsonResponse(adminUser));

    window.history.pushState({}, '', '/admin');
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/administrative overview/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /sign out/i }));

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /sign in to wardwise/i })).toBeInTheDocument();
    });
    expect(window.localStorage.getItem('wardwise.auth.token')).toBeNull();
  });

  it('blocks citizen role from accessing /admin', async () => {
    const citizen = makeUser({ role: 'citizen' });
    window.localStorage.setItem('wardwise.auth.token', 'citizen-token');
    fetchMock.mockResolvedValueOnce(jsonResponse(citizen));

    window.history.pushState({}, '', '/admin');
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/administrative access required/i)).toBeInTheDocument();
    });
    expect(screen.queryByText(/administrative overview/i)).not.toBeInTheDocument();
  });

  it.each(['ward_official', 'municipality_admin', 'super_admin'] as const)(
    'allows authorized role %s to access /admin on direct route refresh',
    async (role) => {
      const adminUser = makeUser({ full_name: `Admin ${role}`, role });
      window.localStorage.setItem('wardwise.auth.token', 'valid-admin-token');
      fetchMock.mockResolvedValueOnce(jsonResponse(adminUser));

      window.history.pushState({}, '', '/admin');
      render(<App />);

      await waitFor(() => {
        expect(screen.getByText(/administrative overview/i)).toBeInTheDocument();
      });
      expect(screen.getByText(new RegExp(`Admin ${role}`))).toBeInTheDocument();
    },
  );

  it('preserves existing citizen routes', async () => {
    window.history.pushState({}, '', '/explore');
    render(<App />);

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /explore/i })).toBeInTheDocument();
    });
  });
});
