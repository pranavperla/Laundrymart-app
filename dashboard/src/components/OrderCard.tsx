'use client';

import { useState } from 'react';
import { Check, Phone, Clock, IndianRupee, AlertCircle, CheckCircle, XCircle } from 'lucide-react';
import { formatDistanceToNow } from 'date-fns';
import { confirmOrder, rejectOrder } from '@/lib/api';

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
  entry_source?: string;
  owner_response_deadline?: string | null;
  rejection_reason?: string | null;
}

interface OrderCardProps {
  order: Order;
  isSelected: boolean;
  onSelect: () => void;
  onClick: () => void;
  onStatusChange?: () => void;
}

const STATUS_COLORS: Record<string, string> = {
  pending_confirmation: 'bg-amber-100 text-amber-700 animate-pulse',
  received: 'bg-blue-100 text-blue-700',
  washing: 'bg-yellow-100 text-yellow-700',
  ironing: 'bg-orange-100 text-orange-700',
  ready: 'bg-green-100 text-green-700',
  delivered: 'bg-gray-100 text-gray-600',
  cancelled: 'bg-gray-100 text-gray-500',
  rejected: 'bg-red-100 text-red-700',
};

const STATUS_LABELS: Record<string, string> = {
  pending_confirmation: 'Awaiting Confirmation',
  received: 'Received',
  washing: 'Washing',
  ironing: 'Ironing',
  ready: 'Ready',
  delivered: 'Delivered',
  cancelled: 'Cancelled',
  rejected: 'Rejected',
};

export default function OrderCard({ order, isSelected, onSelect, onClick, onStatusChange }: OrderCardProps) {
  const isPaid = order.payment_status !== 'pending';
  const isPendingConfirmation = order.status === 'pending_confirmation';
  const isRejected = order.status === 'rejected';
  const [loading, setLoading] = useState(false);
  const [showRejectModal, setShowRejectModal] = useState(false);
  const [rejectReason, setRejectReason] = useState('');

  const handleConfirm = async (e: React.MouseEvent) => {
    e.stopPropagation();
    setLoading(true);
    try {
      await confirmOrder(order.id);
      onStatusChange?.();
    } catch (error) {
      console.error('Failed to confirm order:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleReject = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!rejectReason.trim()) return;
    setLoading(true);
    try {
      await rejectOrder(order.id, rejectReason);
      setShowRejectModal(false);
      onStatusChange?.();
    } catch (error) {
      console.error('Failed to reject order:', error);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className={`bg-white rounded-xl p-4 shadow-sm border-2 transition-all ${
        isPendingConfirmation
          ? 'border-amber-400 ring-2 ring-amber-200'
          : isSelected
            ? 'border-primary-500'
            : 'border-transparent'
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

      {/* Pending Confirmation Actions */}
      {isPendingConfirmation && (
        <div className="mt-4 pt-3 border-t border-amber-200">
          <div className="flex items-center gap-2 mb-3">
            <AlertCircle className="w-4 h-4 text-amber-600" />
            <span className="text-sm text-amber-700 font-medium">
              WhatsApp order - please confirm
            </span>
            {order.owner_response_deadline && (
              <span className="text-xs text-amber-500 ml-auto">
                Deadline: {new Date(order.owner_response_deadline).toLocaleTimeString('en-IN', {
                  hour: '2-digit',
                  minute: '2-digit',
                })}
              </span>
            )}
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleConfirm}
              disabled={loading}
              className="flex-1 bg-green-500 hover:bg-green-600 text-white py-2 px-4 rounded-lg font-medium flex items-center justify-center gap-2 disabled:opacity-50"
            >
              <CheckCircle className="w-4 h-4" />
              Confirm Order
            </button>
            <button
              onClick={(e) => {
                e.stopPropagation();
                setShowRejectModal(true);
              }}
              disabled={loading}
              className="flex-1 bg-red-500 hover:bg-red-600 text-white py-2 px-4 rounded-lg font-medium flex items-center justify-center gap-2 disabled:opacity-50"
            >
              <XCircle className="w-4 h-4" />
              Reject
            </button>
          </div>
        </div>
      )}

      {/* Rejection Reason Display */}
      {isRejected && order.rejection_reason && (
        <div className="mt-4 pt-3 border-t">
          <div className="flex items-start gap-2 text-sm text-red-600">
            <XCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
            <span>Rejected: {order.rejection_reason}</span>
          </div>
        </div>
      )}

      {/* Reject Modal */}
      {showRejectModal && (
        <div
          className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4"
          onClick={(e) => {
            e.stopPropagation();
            setShowRejectModal(false);
          }}
        >
          <div
            className="bg-white rounded-xl p-6 w-full max-w-md"
            onClick={(e) => e.stopPropagation()}
          >
            <h3 className="text-lg font-bold mb-4">Reject Order #{order.display_id}</h3>
            <textarea
              placeholder="Enter reason for rejection..."
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
              className="w-full p-3 border rounded-lg resize-none h-24 focus:border-primary-500 focus:ring-1 focus:ring-primary-500 outline-none"
            />
            <div className="flex gap-3 mt-4">
              <button
                onClick={() => setShowRejectModal(false)}
                className="flex-1 py-2 px-4 rounded-lg border border-gray-300 font-medium"
              >
                Cancel
              </button>
              <button
                onClick={handleReject}
                disabled={loading || !rejectReason.trim()}
                className="flex-1 bg-red-500 hover:bg-red-600 text-white py-2 px-4 rounded-lg font-medium disabled:opacity-50"
              >
                {loading ? 'Rejecting...' : 'Reject Order'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
