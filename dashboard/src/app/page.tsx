'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  Plus,
  Search,
  Filter,
  CheckSquare,
  Package,
  IndianRupee,
  Users,
  Settings,
  LogOut,
  AlertCircle,
} from 'lucide-react';
import { useAuthStore, useOrdersStore } from '@/lib/store';
import { getOrders, getDashboardSummary, bulkUpdateStatus } from '@/lib/api';
import OrderCard from '@/components/OrderCard';

const STATUS_FILTERS = [
  { value: null, label: 'All', highlight: false },
  { value: 'pending_confirmation', label: 'Pending', highlight: true },
  { value: 'received', label: 'Received', highlight: false },
  { value: 'washing', label: 'Washing', highlight: false },
  { value: 'ironing', label: 'Ironing', highlight: false },
  { value: 'ready', label: 'Ready', highlight: false },
  { value: 'delivered', label: 'Done', highlight: false },
];

const QUICK_ACTIONS = [
  { status: 'washing', label: 'Mark Washing', color: 'bg-yellow-500' },
  { status: 'ironing', label: 'Mark Ironing', color: 'bg-orange-500' },
  { status: 'ready', label: 'Mark Ready', color: 'bg-green-500' },
  { status: 'delivered', label: 'Mark Delivered', color: 'bg-gray-500' },
];

export default function DashboardPage() {
  const router = useRouter();
  const { isAuthenticated, user, tenant, logout } = useAuthStore();
  const { filters, setFilter, selectedOrders, clearSelection } = useOrdersStore();

  const [orders, setOrders] = useState<any[]>([]);
  const [summary, setSummary] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showFilters, setShowFilters] = useState(false);
  const [pendingCount, setPendingCount] = useState(0);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }
    loadData();
  }, [isAuthenticated, filters]);

  const loadData = async () => {
    try {
      setLoading(true);
      const [ordersRes, summaryRes, pendingRes] = await Promise.all([
        getOrders({
          status: filters.status,
          payment: filters.payment,
          date: filters.date,
          search: filters.search || undefined,
        }),
        getDashboardSummary(filters.date),
        getOrders({ status: 'pending_confirmation' }),
      ]);
      setOrders(ordersRes.data.data);
      setSummary(summaryRes.data);
      setPendingCount(pendingRes.data.data?.length || 0);
    } catch (error) {
      console.error('Failed to load data:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleBulkAction = async (status: string) => {
    if (selectedOrders.length === 0) return;

    try {
      await bulkUpdateStatus(selectedOrders, status, true);
      clearSelection();
      loadData();
    } catch (error) {
      console.error('Bulk update failed:', error);
    }
  };

  if (!isAuthenticated) {
    return null;
  }

  return (
    <div className="min-h-screen bg-gray-50 pb-20">
      {/* Header */}
      <header className="bg-white shadow-sm sticky top-0 z-10">
        <div className="px-4 py-3">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h1 className="text-xl font-bold text-gray-900">{tenant?.name || 'LaundryOS'}</h1>
              <p className="text-sm text-gray-500">Welcome, {user?.name || 'Owner'}</p>
            </div>
            <button
              onClick={() => router.push('/orders/new')}
              className="bg-primary-500 text-white p-3 rounded-full shadow-lg"
            >
              <Plus className="w-6 h-6" />
            </button>
          </div>

          {/* Search */}
          <div className="flex gap-2">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input
                type="text"
                placeholder="Search orders..."
                value={filters.search}
                onChange={(e) => setFilter('search', e.target.value)}
                className="w-full pl-10 pr-4 py-3 rounded-xl border border-gray-200 focus:border-primary-500 focus:ring-1 focus:ring-primary-500 outline-none"
              />
            </div>
            <button
              onClick={() => setShowFilters(!showFilters)}
              className={`p-3 rounded-xl border ${
                showFilters ? 'bg-primary-500 text-white border-primary-500' : 'border-gray-200'
              }`}
            >
              <Filter className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Status Filters */}
        <div className="px-4 pb-3 overflow-x-auto">
          <div className="flex gap-2">
            {STATUS_FILTERS.map((filter) => (
              <button
                key={filter.label}
                onClick={() => setFilter('status', filter.value)}
                className={`px-4 py-2 rounded-full text-sm font-medium whitespace-nowrap transition-colors flex items-center gap-1 ${
                  filters.status === filter.value
                    ? filter.highlight
                      ? 'bg-amber-500 text-white'
                      : 'bg-primary-500 text-white'
                    : filter.highlight && pendingCount > 0
                      ? 'bg-amber-100 text-amber-700 border border-amber-300'
                      : 'bg-gray-100 text-gray-700'
                }`}
              >
                {filter.highlight && pendingCount > 0 && (
                  <AlertCircle className="w-3 h-3" />
                )}
                {filter.label}
                {filter.highlight && pendingCount > 0 && (
                  <span className="bg-amber-600 text-white text-xs px-1.5 py-0.5 rounded-full ml-1">
                    {pendingCount}
                  </span>
                )}
              </button>
            ))}
          </div>
        </div>
      </header>

      {/* Pending Confirmation Alert */}
      {pendingCount > 0 && (
        <div
          className="mx-4 mt-4 bg-amber-50 border border-amber-200 rounded-xl p-4 cursor-pointer"
          onClick={() => setFilter('status', 'pending_confirmation')}
        >
          <div className="flex items-center gap-3">
            <div className="bg-amber-100 p-2 rounded-full">
              <AlertCircle className="w-6 h-6 text-amber-600" />
            </div>
            <div className="flex-1">
              <p className="font-medium text-amber-900">
                {pendingCount} order{pendingCount > 1 ? 's' : ''} awaiting confirmation
              </p>
              <p className="text-sm text-amber-700">
                Tap to review and confirm WhatsApp orders
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Summary Cards */}
      {summary && (
        <div className="px-4 py-4 grid grid-cols-2 gap-3">
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <p className="text-sm text-gray-500">Today's Orders</p>
            <p className="text-2xl font-bold">{summary.orders.total}</p>
          </div>
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <p className="text-sm text-gray-500">Revenue</p>
            <p className="text-2xl font-bold text-green-600">₹{summary.revenue.total}</p>
          </div>
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <p className="text-sm text-gray-500">Ready for Pickup</p>
            <p className="text-2xl font-bold text-orange-500">{summary.orders.ready}</p>
          </div>
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <p className="text-sm text-gray-500">Pending Payment</p>
            <p className="text-2xl font-bold text-red-500">₹{summary.revenue.pending}</p>
          </div>
        </div>
      )}

      {/* Bulk Actions */}
      {selectedOrders.length > 0 && (
        <div className="fixed bottom-20 left-4 right-4 bg-white rounded-xl shadow-lg p-4 z-20">
          <p className="text-sm text-gray-500 mb-3">{selectedOrders.length} orders selected</p>
          <div className="grid grid-cols-4 gap-2">
            {QUICK_ACTIONS.map((action) => (
              <button
                key={action.status}
                onClick={() => handleBulkAction(action.status)}
                className={`${action.color} text-white py-2 px-3 rounded-lg text-xs font-medium`}
              >
                {action.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Orders List */}
      <div className="px-4 space-y-3">
        {loading ? (
          <div className="text-center py-12">
            <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full mx-auto"></div>
            <p className="mt-4 text-gray-500">Loading orders...</p>
          </div>
        ) : orders.length === 0 ? (
          <div className="text-center py-12">
            <Package className="w-12 h-12 text-gray-300 mx-auto" />
            <p className="mt-4 text-gray-500">No orders found</p>
          </div>
        ) : (
          orders.map((order) => (
            <OrderCard
              key={order.id}
              order={order}
              isSelected={selectedOrders.includes(order.id)}
              onSelect={() => {
                const store = useOrdersStore.getState();
                store.toggleOrderSelection(order.id);
              }}
              onClick={() => router.push(`/orders/${order.id}`)}
              onStatusChange={loadData}
            />
          ))
        )}
      </div>

      {/* Bottom Navigation */}
      <nav className="fixed bottom-0 left-0 right-0 bg-white border-t px-6 py-2">
        <div className="flex justify-around">
          <button className="flex flex-col items-center p-2 text-primary-500">
            <Package className="w-6 h-6" />
            <span className="text-xs mt-1">Orders</span>
          </button>
          <button
            onClick={() => router.push('/customers')}
            className="flex flex-col items-center p-2 text-gray-400"
          >
            <Users className="w-6 h-6" />
            <span className="text-xs mt-1">Customers</span>
          </button>
          <button
            onClick={() => router.push('/payments')}
            className="flex flex-col items-center p-2 text-gray-400"
          >
            <IndianRupee className="w-6 h-6" />
            <span className="text-xs mt-1">Payments</span>
          </button>
          <button
            onClick={() => router.push('/settings')}
            className="flex flex-col items-center p-2 text-gray-400"
          >
            <Settings className="w-6 h-6" />
            <span className="text-xs mt-1">Settings</span>
          </button>
        </div>
      </nav>
    </div>
  );
}
