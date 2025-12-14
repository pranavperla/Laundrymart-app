'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import {
  ArrowLeft,
  Phone,
  User,
  Plus,
  Minus,
  Trash2,
  Loader2,
  CheckCircle,
} from 'lucide-react';
import { useAuthStore } from '@/lib/store';
import { createOrder, getCustomerByPhone, getSettings } from '@/lib/api';

interface OrderItem {
  name: string;
  qty: number;
  price: number;
}

const DEFAULT_ITEMS = [
  { name: 'Shirt (Wash & Iron)', price: 30 },
  { name: 'Shirt (Iron only)', price: 15 },
  { name: 'Pant (Wash & Iron)', price: 40 },
  { name: 'Pant (Iron only)', price: 20 },
  { name: 'Saree', price: 80 },
  { name: 'Bedsheet (Single)', price: 50 },
  { name: 'Bedsheet (Double)', price: 80 },
  { name: 'Blanket', price: 150 },
];

export default function NewOrderPage() {
  const router = useRouter();
  const { isAuthenticated } = useAuthStore();

  const [phone, setPhone] = useState('');
  const [customerName, setCustomerName] = useState('');
  const [existingCustomer, setExistingCustomer] = useState<any>(null);
  const [items, setItems] = useState<OrderItem[]>([]);
  const [priceList, setPriceList] = useState(DEFAULT_ITEMS);
  const [notes, setNotes] = useState('');
  const [loading, setLoading] = useState(false);
  const [success, setSuccess] = useState(false);
  const [searchingCustomer, setSearchingCustomer] = useState(false);

  useEffect(() => {
    if (!isAuthenticated) {
      router.push('/login');
      return;
    }
    loadSettings();
  }, [isAuthenticated]);

  const loadSettings = async () => {
    try {
      const response = await getSettings();
      if (response.data.price_list?.length > 0) {
        setPriceList(response.data.price_list);
      }
    } catch (error) {
      console.error('Failed to load settings:', error);
    }
  };

  const searchCustomer = async () => {
    if (phone.length < 10) return;

    setSearchingCustomer(true);
    try {
      let formattedPhone = phone.replace(/\D/g, '');
      if (formattedPhone.length === 10) {
        formattedPhone = `+91${formattedPhone}`;
      }

      const response = await getCustomerByPhone(formattedPhone);
      setExistingCustomer(response.data);
      setCustomerName(response.data.name || '');
    } catch (error) {
      setExistingCustomer(null);
    } finally {
      setSearchingCustomer(false);
    }
  };

  const addItem = (item: { name: string; price: number }) => {
    const existing = items.find((i) => i.name === item.name);
    if (existing) {
      setItems(
        items.map((i) =>
          i.name === item.name ? { ...i, qty: i.qty + 1 } : i
        )
      );
    } else {
      setItems([...items, { name: item.name, qty: 1, price: item.price }]);
    }
  };

  const updateQty = (name: string, delta: number) => {
    setItems(
      items
        .map((i) => (i.name === name ? { ...i, qty: i.qty + delta } : i))
        .filter((i) => i.qty > 0)
    );
  };

  const removeItem = (name: string) => {
    setItems(items.filter((i) => i.name !== name));
  };

  const total = items.reduce((sum, item) => sum + item.price * item.qty, 0);

  const handleSubmit = async () => {
    if (!phone || items.length === 0) return;

    setLoading(true);
    try {
      let formattedPhone = phone.replace(/\D/g, '');
      if (formattedPhone.length === 10) {
        formattedPhone = `+91${formattedPhone}`;
      }

      await createOrder({
        customer_phone: formattedPhone,
        customer_name: customerName || undefined,
        items: items.map((i) => ({
          name: i.name,
          qty: i.qty,
          price: i.price,
        })),
        notes: notes || undefined,
        send_whatsapp: true,
      });

      setSuccess(true);
      setTimeout(() => {
        router.push('/');
      }, 1500);
    } catch (error) {
      console.error('Failed to create order:', error);
    } finally {
      setLoading(false);
    }
  };

  if (!isAuthenticated) return null;

  if (success) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <CheckCircle className="w-16 h-16 text-green-500 mx-auto" />
          <h2 className="text-2xl font-bold mt-4">Order Created!</h2>
          <p className="text-gray-500 mt-2">WhatsApp sent to customer</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 pb-32">
      {/* Header */}
      <header className="bg-white shadow-sm sticky top-0 z-10">
        <div className="px-4 py-3 flex items-center gap-4">
          <button onClick={() => router.back()} className="p-2">
            <ArrowLeft className="w-6 h-6" />
          </button>
          <h1 className="text-xl font-bold">New Order</h1>
        </div>
      </header>

      <div className="p-4 space-y-6">
        {/* Customer Section */}
        <div className="bg-white rounded-xl p-4 shadow-sm">
          <h2 className="font-semibold mb-4">Customer</h2>

          <div className="space-y-4">
            <div>
              <label className="block text-sm text-gray-500 mb-1">Phone Number *</label>
              <div className="relative">
                <Phone className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                <input
                  type="tel"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  onBlur={searchCustomer}
                  placeholder="9876543210"
                  className="w-full pl-10 pr-4 py-3 rounded-xl border border-gray-200 focus:border-primary-500 outline-none"
                />
                {searchingCustomer && (
                  <Loader2 className="absolute right-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400 animate-spin" />
                )}
              </div>
              {existingCustomer && (
                <p className="text-sm text-green-600 mt-1">
                  Repeat customer • {existingCustomer.total_orders} orders
                </p>
              )}
            </div>

            <div>
              <label className="block text-sm text-gray-500 mb-1">Name</label>
              <div className="relative">
                <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
                <input
                  type="text"
                  value={customerName}
                  onChange={(e) => setCustomerName(e.target.value)}
                  placeholder="Customer name"
                  className="w-full pl-10 pr-4 py-3 rounded-xl border border-gray-200 focus:border-primary-500 outline-none"
                />
              </div>
            </div>
          </div>
        </div>

        {/* Items Section */}
        <div className="bg-white rounded-xl p-4 shadow-sm">
          <h2 className="font-semibold mb-4">Items</h2>

          {/* Quick Add Buttons */}
          <div className="flex flex-wrap gap-2 mb-4">
            {priceList.slice(0, 6).map((item) => (
              <button
                key={item.name}
                onClick={() => addItem(item)}
                className="px-3 py-2 bg-gray-100 rounded-lg text-sm hover:bg-gray-200 transition-colors"
              >
                {item.name.split(' ')[0]} ₹{item.price}
              </button>
            ))}
          </div>

          {/* Selected Items */}
          {items.length > 0 ? (
            <div className="space-y-3">
              {items.map((item) => (
                <div
                  key={item.name}
                  className="flex items-center justify-between py-2 border-b"
                >
                  <div className="flex-1">
                    <p className="font-medium">{item.name}</p>
                    <p className="text-sm text-gray-500">₹{item.price} each</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <button
                      onClick={() => updateQty(item.name, -1)}
                      className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center"
                    >
                      <Minus className="w-4 h-4" />
                    </button>
                    <span className="w-8 text-center font-medium">{item.qty}</span>
                    <button
                      onClick={() => updateQty(item.name, 1)}
                      className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center"
                    >
                      <Plus className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => removeItem(item.name)}
                      className="w-8 h-8 rounded-full text-red-500 flex items-center justify-center"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-400 text-center py-8">Tap items above to add</p>
          )}
        </div>

        {/* Notes */}
        <div className="bg-white rounded-xl p-4 shadow-sm">
          <h2 className="font-semibold mb-4">Notes (Optional)</h2>
          <textarea
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Special instructions..."
            className="w-full p-3 rounded-xl border border-gray-200 focus:border-primary-500 outline-none resize-none"
            rows={2}
          />
        </div>
      </div>

      {/* Bottom Bar */}
      <div className="fixed bottom-0 left-0 right-0 bg-white border-t px-4 py-4">
        <div className="flex items-center justify-between mb-3">
          <span className="text-gray-500">Total Amount</span>
          <span className="text-2xl font-bold">₹{total}</span>
        </div>
        <button
          onClick={handleSubmit}
          disabled={!phone || items.length === 0 || loading}
          className="w-full bg-primary-500 text-white py-4 rounded-xl font-medium text-lg disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {loading ? (
            <Loader2 className="w-5 h-5 animate-spin" />
          ) : (
            'Create Order'
          )}
        </button>
      </div>
    </div>
  );
}
