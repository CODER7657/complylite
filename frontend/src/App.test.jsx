import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';

// The pages fetch on mount; this test is about the shell, not the backend.
vi.mock('./services/api', () => {
  const ok = () => Promise.resolve({ data: {} });
  return {
    default: {},
    authAPI: { login: vi.fn() },
    dataAPI: { getTableInfo: ok },
    alertsAPI: { getAlerts: () => Promise.resolve({ data: [] }), getAlertStats: ok },
    dashboardAPI: { getStats: ok, getRecentActivity: () => Promise.resolve({ data: [] }), getComplianceScore: ok },
  };
});

import App from './App';

describe('App', () => {
  it('shows the sign-in form when there is no token', () => {
    render(<App />);
    expect(screen.getByPlaceholderText('admin')).toBeInTheDocument();
    expect(screen.queryByText('Logout')).not.toBeInTheDocument();
  });

  it('shows the navigation shell when a token is stored', async () => {
    localStorage.setItem('auth_token', 'token');
    render(<App />);
    expect(await screen.findByText('Logout')).toBeInTheDocument();
    expect(screen.getByText('Rule Settings')).toBeInTheDocument();
  });
});
