'use client';

import { Check, Phone, Clock, IndianRupee } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';

interface OrderItem {
  name: string;
  qty: number;
  price: number;
  total: number;
}

interface Order {
  id: string;
  order_number: number;
  display_id: string;
  customer: {
    id: string;
    name: string | null;
    phone: string;
    total_orders: number;
  };
  items: OrderItem[];
  total_amount: number;
  status: string;
  payment_status: string;
  expected_ready_at: string | null;
  created_at: string;
}

interface OrderCardProps {
  order: Order;
  isSelected: boolean;
  onSelect: () => void;
  onClick: () => void;
}

const STATUS_COLORS: Record<string, string> = {
  received: 'bg-blue-100 text-blue-700',
  washing: 'bg-yellow-100 text-yellow-700',
  ironing: 'bg-orange-100 text-orange-700',
  ready: 'bg-green-100 text-green-700',
  delivered: 'bg-gray-100 text-gray-600',
};

const STATUS_LABELS: Record<string, string> = {
  received: 'Received',
  washing: 'Washing',
  ironing: 'Ironing',
  ready: 'Ready',
  delivered: 'Delivered',
};

export default function OrderCard({ order, isSelected, onSelect, onClick }: OrderCardProps) {
  const isPaid = order.payment_status !== 'pending';

  return (
    <div
      className={`bg-white rounded-xl p-4 shadow-sm border-2 transition-all ${
        isSelected ? 'border-primary-500' : 'border-transparent'
      }`}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <button
            onClick={(e) => {
              e.stopPropagation();
              onSelect();
            }}
            className={`w-6 h-6 rounded-md border-2 flex items-center justify-center ${
              isSelected
                ? 'bg-primary-500 border-primary-500'
                : 'border-gray-300'
            }`}
          >
            {isSelected && <Check className="w-4 h-4 text-white" />}
          </button>
          <div onClick={onClick} className="cursor-pointer">
            <p className="font-bold text-lg">{order.display_id}</p>
            <p className="text-sm text-gray-500">
              {formatDistanceToNow(new Date(order.created_at), { addSuffix: true })}
            </p>
          </div>
        </div>
        <span className={`px-3 py-1 rounded-full text-sm font-medium ${STATUS_COLORS[order.status]}`}>
          {STATUS_LABELS[order.status]}
        </span>
      </div>

      {/* Customer */}
      <div onClick={onClick} className="cursor-pointer mb-3">
        <div className="flex items-center gap-2 text-gray-700">
          <span className="font-medium">{order.customer.name || 'Customer'}</span>
          {order.customer.total_orders > 1 && (
            <span className="text-xs bg-gray-100 px-2 py-0.5 rounded-full">
              Repeat
            </span>
          )}
        </div>
        <div className="flex items-center gap-1 text-sm text-gray-500">
          <Phone className="w-3 h-3" />
          {order.customer.phone}
        </div>
      </div>

      {/* Items */}
      <div onClick={onClick} className="cursor-pointer mb-3">
        <p className="text-sm text-gray-600">
          {order.items.map((item) => `${item.qty}x ${item.name}`).join(', ')}
        </p>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between pt-3 border-t">
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-1">
            <IndianRupee className="w-4 h-4 text-gray-500" />
            <span className="font-bold text-lg">{order.total_amount}</span>
          </div>
          <span
            className={`px-2 py-1 rounded text-xs font-medium ${
              isPaid ? 'bg-green-100 text-green-700' : 'bg-red-100 text-red-700'
            }`}
          >
            {isPaid ? 'Paid' : 'Pending'}
          </span>
        </div>
        {order.expected_ready_at && (
          <div className="flex items-center gap-1 text-sm text-gray-500">
            <Clock className="w-4 h-4" />
            <span>
              {new Date(order.expected_ready_at).toLocaleDateString('en-IN', {
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit',
              })}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
