import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface User {
  id: string;
  name: string | null;
  phone: string;
  role: string;
}

interface Tenant {
  id: string;
  name: string;
  phone: string;
}

interface AuthState {
  user: User | null;
  tenant: Tenant | null;
  accessToken: string | null;
  refreshToken: string | null;
  isAuthenticated: boolean;
  login: (data: { user: User; tenant: Tenant; access_token: string; refresh_token: string }) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      tenant: null,
      accessToken: null,
      refreshToken: null,
      isAuthenticated: false,
      login: (data) => {
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        set({
          user: data.user,
          tenant: data.tenant,
          accessToken: data.access_token,
          refreshToken: data.refresh_token,
          isAuthenticated: true,
        });
      },
      logout: () => {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        set({
          user: null,
          tenant: null,
          accessToken: null,
          refreshToken: null,
          isAuthenticated: false,
        });
      },
    }),
    {
      name: 'auth-storage',
    }
  )
);

// Order filters state
interface OrderFilters {
  status: string | null;
  payment: string | null;
  date: string;
  search: string;
}

interface OrdersState {
  filters: OrderFilters;
  selectedOrders: string[];
  setFilter: (key: keyof OrderFilters, value: string | null) => void;
  toggleOrderSelection: (orderId: string) => void;
  clearSelection: () => void;
  selectAll: (orderIds: string[]) => void;
}

export const useOrdersStore = create<OrdersState>((set) => ({
  filters: {
    status: null,
    payment: null,
    date: 'today',
    search: '',
  },
  selectedOrders: [],
  setFilter: (key, value) =>
    set((state) => ({
      filters: { ...state.filters, [key]: value },
    })),
  toggleOrderSelection: (orderId) =>
    set((state) => ({
      selectedOrders: state.selectedOrders.includes(orderId)
        ? state.selectedOrders.filter((id) => id !== orderId)
        : [...state.selectedOrders, orderId],
    })),
  clearSelection: () => set({ selectedOrders: [] }),
  selectAll: (orderIds) => set({ selectedOrders: orderIds }),
}));
