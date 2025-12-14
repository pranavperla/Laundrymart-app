import axios from 'axios';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle token refresh
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth
export const sendOTP = (phone: string) =>
  api.post('/auth/otp/send', { phone });

export const verifyOTP = (phone: string, otp: string) =>
  api.post('/auth/otp/verify', { phone, otp });

// Orders
export const getOrders = (params?: Record<string, any>) =>
  api.get('/orders', { params });

export const getOrder = (id: string) =>
  api.get(`/orders/${id}`);

export const createOrder = (data: any) =>
  api.post('/orders', data);

export const updateOrderStatus = (id: string, status: string, sendWhatsapp = true) =>
  api.patch(`/orders/${id}/status`, { status, send_whatsapp: sendWhatsapp });

export const bulkUpdateStatus = (orderIds: string[], status: string, sendWhatsapp = true) =>
  api.post('/orders/bulk/status', { order_ids: orderIds, status, send_whatsapp: sendWhatsapp });

// Customers
export const getCustomers = (params?: Record<string, any>) =>
  api.get('/customers', { params });

export const getCustomerByPhone = (phone: string) =>
  api.get(`/customers/phone/${encodeURIComponent(phone)}`);

export const getCustomer = (id: string) =>
  api.get(`/customers/${id}`);

// Payments
export const generateUPILink = (orderId: string) =>
  api.post('/payments/upi-link', { order_id: orderId });

export const markOrderPaid = (orderId: string, method: string, amount?: number) =>
  api.post(`/payments/${orderId}/mark-paid`, { method, amount });

export const getPendingPayments = () =>
  api.get('/payments/pending');

// Dashboard
export const getDashboardSummary = (period = 'today') =>
  api.get('/dashboard/summary', { params: { period } });

// Settings
export const getSettings = () =>
  api.get('/settings');

export const updateSettings = (data: any) =>
  api.patch('/settings', data);

export default api;
