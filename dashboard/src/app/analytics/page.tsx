'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  TrendingUp,
  TrendingDown,
  Package,
  IndianRupee,
  Users,
  Settings,
  BarChart3,
  Calendar,
  ArrowLeft,
  RefreshCw,
} from 'lucide-react';
import { useAuthStore } from '@/lib/store';
import { getDashboardSummary } from '@/lib/api';

interface TrendData {
  date: string;
  orders: number;
  revenue: number;
}

interface SummaryData {
  orders: {
    total: number;
    delivered: number;
    ready: number;
    pending: number;
  };
  revenue: {
    total: number;
    pending: number;
    collected: number;
  };
  customers: {
    new: number;
    repeat: number;
  };
}

const PERIOD_OPTIONS = [
  { value: 'today', label: 'Today' },
  { value: 'week', label: 'This Week' },
  { value: 'month', label: 'This Month' },
];

export default function AnalyticsPage() {
  const router = useRouter();
  const { isAuthenticated, tenant } = useAuthStore();
  const [period, setPeriod] = useState('week');
  const [summary, setSummary] = useState<SummaryData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }
    loadData();
  }, [isAuthenticated, period]);

  const loadData = async () => {
    try {
      setLoading(true);
      const summaryRes = await getDashboardSummary(period);
      setSummary(summaryRes.data);
    } catch (error) {
      console.error('Failed to load analytics:', error);
    } finally {
      setLoading(false);
    }
  };

  if (!isAuthenticated) {
    return null;
  }

  const calculateGrowth = (current: number, previous: number) => {
    if (previous === 0) return current > 0 ? 100 : 0;
    return ((current - previous) / previous) * 100;
  };

  return (
    <div className="min-h-screen bg-gray-50 pb-20">
      {/* Header */}
      <header className="bg-white shadow-sm sticky top-0 z-10">
        <div className="px-4 py-3">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-3">
              <button
                onClick={() => router.back()}
                className="p-2 -ml-2 rounded-full hover:bg-gray-100"
              >
                <ArrowLeft className="w-5 h-5" />
              </button>
              <div>
                <h1 className="text-xl font-bold text-gray-900">Analytics</h1>
                <p className="text-sm text-gray-500">{tenant?.name || 'LaundryOS'}</p>
              </div>
            </div>
            <button
              onClick={loadData}
              className="p-2 rounded-full hover:bg-gray-100"
            >
              <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>

          {/* Period Selector */}
          <div className="flex gap-2">
            {PERIOD_OPTIONS.map((option) => (
              <button
                key={option.value}
                onClick={() => setPeriod(option.value)}
                className={`flex-1 py-2 px-4 rounded-lg text-sm font-medium transition-colors ${
                  period === option.value
                    ? 'bg-primary-500 text-white'
                    : 'bg-gray-100 text-gray-700'
                }`}
              >
                {option.label}
              </button>
            ))}
          </div>
        </div>
      </header>

      {loading ? (
        <div className="flex items-center justify-center py-20">
          <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full"></div>
        </div>
      ) : (
        <div className="px-4 py-4 space-y-4">
          {/* Key Metrics */}
          <div className="grid grid-cols-2 gap-3">
            <MetricCard
              title="Total Orders"
              value={summary?.orders.total || 0}
              icon={<Package className="w-5 h-5" />}
              color="blue"
            />
            <MetricCard
              title="Revenue"
              value={`₹${(summary?.revenue.total || 0).toLocaleString()}`}
              icon={<IndianRupee className="w-5 h-5" />}
              color="green"
            />
            <MetricCard
              title="Delivered"
              value={summary?.orders.delivered || 0}
              icon={<TrendingUp className="w-5 h-5" />}
              color="emerald"
            />
            <MetricCard
              title="Ready"
              value={summary?.orders.ready || 0}
              icon={<BarChart3 className="w-5 h-5" />}
              color="orange"
            />
          </div>

          {/* Revenue Breakdown */}
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <h3 className="font-semibold text-gray-900 mb-4">Revenue Breakdown</h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-gray-600">Collected</span>
                <span className="font-medium text-green-600">
                  ₹{(summary?.revenue.collected || 0).toLocaleString()}
                </span>
              </div>
              <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-green-500 rounded-full"
                  style={{
                    width: `${
                      summary?.revenue.total
                        ? ((summary?.revenue.collected || 0) / summary.revenue.total) * 100
                        : 0
                    }%`,
                  }}
                />
              </div>
              <div className="flex justify-between items-center">
                <span className="text-gray-600">Pending</span>
                <span className="font-medium text-red-600">
                  ₹{(summary?.revenue.pending || 0).toLocaleString()}
                </span>
              </div>
              <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                <div
                  className="h-full bg-red-500 rounded-full"
                  style={{
                    width: `${
                      summary?.revenue.total
                        ? ((summary?.revenue.pending || 0) / summary.revenue.total) * 100
                        : 0
                    }%`,
                  }}
                />
              </div>
            </div>
          </div>

          {/* Order Status Distribution */}
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <h3 className="font-semibold text-gray-900 mb-4">Order Status</h3>
            <div className="grid grid-cols-2 gap-4">
              <StatusCard
                label="Pending"
                count={summary?.orders.pending || 0}
                color="amber"
              />
              <StatusCard
                label="Ready"
                count={summary?.orders.ready || 0}
                color="orange"
              />
              <StatusCard
                label="Delivered"
                count={summary?.orders.delivered || 0}
                color="green"
              />
              <StatusCard
                label="Total"
                count={summary?.orders.total || 0}
                color="blue"
              />
            </div>
          </div>

          {/* Customer Insights */}
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <h3 className="font-semibold text-gray-900 mb-4">Customer Insights</h3>
            <div className="grid grid-cols-2 gap-4">
              <div className="text-center p-4 bg-blue-50 rounded-lg">
                <p className="text-3xl font-bold text-blue-600">
                  {summary?.customers.new || 0}
                </p>
                <p className="text-sm text-blue-700">New Customers</p>
              </div>
              <div className="text-center p-4 bg-purple-50 rounded-lg">
                <p className="text-3xl font-bold text-purple-600">
                  {summary?.customers.repeat || 0}
                </p>
                <p className="text-sm text-purple-700">Repeat Orders</p>
              </div>
            </div>
          </div>

          {/* Quick Stats */}
          <div className="bg-white rounded-xl p-4 shadow-sm">
            <h3 className="font-semibold text-gray-900 mb-4">Quick Stats</h3>
            <div className="space-y-3">
              <QuickStat
                label="Average Order Value"
                value={`₹${
                  summary?.orders.total
                    ? Math.round((summary?.revenue.total || 0) / summary.orders.total)
                    : 0
                }`}
              />
              <QuickStat
                label="Collection Rate"
                value={`${
                  summary?.revenue.total
                    ? Math.round(
                        ((summary?.revenue.collected || 0) / summary.revenue.total) * 100
                      )
                    : 0
                }%`}
              />
              <QuickStat
                label="Delivery Rate"
                value={`${
                  summary?.orders.total
                    ? Math.round(
                        ((summary?.orders.delivered || 0) / summary.orders.total) * 100
                      )
                    : 0
                }%`}
              />
            </div>
          </div>
        </div>
      )}

      {/* Bottom Navigation */}
      <nav className="fixed bottom-0 left-0 right-0 bg-white border-t px-6 py-2">
        <div className="flex justify-around">
          <button
            onClick={() => router.push('/')}
            className="flex flex-col items-center p-2 text-gray-400"
          >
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
          <button className="flex flex-col items-center p-2 text-primary-500">
            <BarChart3 className="w-6 h-6" />
            <span className="text-xs mt-1">Analytics</span>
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

function MetricCard({
  title,
  value,
  icon,
  color,
}: {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  color: string;
}) {
  const colorClasses: Record<string, string> = {
    blue: 'bg-blue-50 text-blue-600',
    green: 'bg-green-50 text-green-600',
    emerald: 'bg-emerald-50 text-emerald-600',
    orange: 'bg-orange-50 text-orange-600',
    red: 'bg-red-50 text-red-600',
  };

  return (
    <div className="bg-white rounded-xl p-4 shadow-sm">
      <div className="flex items-center justify-between mb-2">
        <div className={`p-2 rounded-lg ${colorClasses[color]}`}>{icon}</div>
      </div>
      <p className="text-2xl font-bold">{value}</p>
      <p className="text-sm text-gray-500">{title}</p>
    </div>
  );
}

function StatusCard({
  label,
  count,
  color,
}: {
  label: string;
  count: number;
  color: string;
}) {
  const colorClasses: Record<string, string> = {
    amber: 'bg-amber-100 text-amber-700',
    orange: 'bg-orange-100 text-orange-700',
    green: 'bg-green-100 text-green-700',
    blue: 'bg-blue-100 text-blue-700',
  };

  return (
    <div className={`p-3 rounded-lg ${colorClasses[color]}`}>
      <p className="text-2xl font-bold">{count}</p>
      <p className="text-sm">{label}</p>
    </div>
  );
}

function QuickStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between items-center py-2 border-b border-gray-100 last:border-0">
      <span className="text-gray-600">{label}</span>
      <span className="font-semibold">{value}</span>
    </div>
  );
}
