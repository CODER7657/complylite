import { afterEach, describe, expect, it, vi } from 'vitest';
import api from './api';

const requestHandler = api.interceptors.request.handlers[0].fulfilled;
const errorHandler = api.interceptors.response.handlers[0].rejected;

describe('api client', () => {
  afterEach(() => vi.unstubAllEnvs());

  it('talks to the local backend when VITE_API_URL is not set', () => {
    expect(api.defaults.baseURL).toBe('http://localhost:8000');
  });

  it('attaches the stored token as a bearer header', () => {
    localStorage.setItem('auth_token', 'abc');
    const config = requestHandler({ headers: {} });
    expect(config.headers.Authorization).toBe('Bearer abc');
  });

  it('sends no Authorization header when signed out', () => {
    const config = requestHandler({ headers: {} });
    expect(config.headers.Authorization).toBeUndefined();
  });

  it('drops the token on a 401 and still rejects the call', async () => {
    localStorage.setItem('auth_token', 'stale');
    const replace = vi.fn();
    vi.spyOn(window, 'location', 'get').mockReturnValue({ pathname: '/alerts', replace });
    const error = { response: { status: 401 } };
    await expect(errorHandler(error)).rejects.toBe(error);
    expect(localStorage.getItem('auth_token')).toBeNull();
    expect(replace).toHaveBeenCalledWith('/login');
  });

  it('keeps the token on other errors', async () => {
    localStorage.setItem('auth_token', 'good');
    const error = { response: { status: 500 } };
    await expect(errorHandler(error)).rejects.toBe(error);
    expect(localStorage.getItem('auth_token')).toBe('good');
  });

  it('copes with a network error that has no response', async () => {
    const error = new Error('Network Error');
    await expect(errorHandler(error)).rejects.toBe(error);
  });
});
