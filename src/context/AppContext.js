import React, { createContext, useContext, useReducer, useEffect } from 'react';
import AsyncStorage from '@react-native-async-storage/async-storage';

const AppContext = createContext();

const initialState = {
  user: {
    name: 'John Doe',
    email: 'john@example.com',
    phone: '+1 234 567 8900',
    address: '123 Main Street, City, State 12345',
  },
  cart: [],
  orders: [],
  savedAddresses: [
    {
      id: '1',
      label: 'Home',
      address: '123 Main Street, City, State 12345',
      isDefault: true,
    },
    {
      id: '2',
      label: 'Office',
      address: '456 Business Ave, City, State 12345',
      isDefault: false,
    },
  ],
  selectedAddress: null,
  selectedTimeSlot: null,
  selectedDate: null,
};

function appReducer(state, action) {
  switch (action.type) {
    case 'ADD_TO_CART': {
      const existingItem = state.cart.find(
        (item) => item.service.id === action.payload.service.id
      );
      if (existingItem) {
        return {
          ...state,
          cart: state.cart.map((item) =>
            item.service.id === action.payload.service.id
              ? { ...item, quantity: item.quantity + action.payload.quantity }
              : item
          ),
        };
      }
      return {
        ...state,
        cart: [...state.cart, action.payload],
      };
    }

    case 'REMOVE_FROM_CART':
      return {
        ...state,
        cart: state.cart.filter((item) => item.service.id !== action.payload),
      };

    case 'UPDATE_CART_QUANTITY':
      return {
        ...state,
        cart: state.cart.map((item) =>
          item.service.id === action.payload.serviceId
            ? { ...item, quantity: Math.max(0, action.payload.quantity) }
            : item
        ).filter((item) => item.quantity > 0),
      };

    case 'CLEAR_CART':
      return {
        ...state,
        cart: [],
        selectedAddress: null,
        selectedTimeSlot: null,
        selectedDate: null,
      };

    case 'SET_SELECTED_ADDRESS':
      return {
        ...state,
        selectedAddress: action.payload,
      };

    case 'SET_SELECTED_TIME_SLOT':
      return {
        ...state,
        selectedTimeSlot: action.payload,
      };

    case 'SET_SELECTED_DATE':
      return {
        ...state,
        selectedDate: action.payload,
      };

    case 'ADD_ORDER': {
      const newOrder = {
        ...action.payload,
        id: `ORD-${Date.now()}`,
        createdAt: new Date().toISOString(),
        status: 'confirmed',
        statusHistory: [
          {
            status: 'confirmed',
            timestamp: new Date().toISOString(),
            message: 'Order confirmed',
          },
        ],
      };
      return {
        ...state,
        orders: [newOrder, ...state.orders],
      };
    }

    case 'UPDATE_ORDER_STATUS':
      return {
        ...state,
        orders: state.orders.map((order) =>
          order.id === action.payload.orderId
            ? {
                ...order,
                status: action.payload.status,
                statusHistory: [
                  ...order.statusHistory,
                  {
                    status: action.payload.status,
                    timestamp: new Date().toISOString(),
                    message: action.payload.message,
                  },
                ],
              }
            : order
        ),
      };

    case 'UPDATE_USER':
      return {
        ...state,
        user: { ...state.user, ...action.payload },
      };

    case 'ADD_ADDRESS':
      return {
        ...state,
        savedAddresses: [...state.savedAddresses, action.payload],
      };

    case 'LOAD_STATE':
      return {
        ...state,
        ...action.payload,
      };

    default:
      return state;
  }
}

export function AppProvider({ children }) {
  const [state, dispatch] = useReducer(appReducer, initialState);

  // Load saved state from AsyncStorage
  useEffect(() => {
    const loadState = async () => {
      try {
        const savedOrders = await AsyncStorage.getItem('orders');
        if (savedOrders) {
          dispatch({
            type: 'LOAD_STATE',
            payload: { orders: JSON.parse(savedOrders) },
          });
        }
      } catch (error) {
        console.log('Error loading state:', error);
      }
    };
    loadState();
  }, []);

  // Save orders to AsyncStorage
  useEffect(() => {
    const saveOrders = async () => {
      try {
        await AsyncStorage.setItem('orders', JSON.stringify(state.orders));
      } catch (error) {
        console.log('Error saving orders:', error);
      }
    };
    if (state.orders.length > 0) {
      saveOrders();
    }
  }, [state.orders]);

  const addToCart = (service, quantity = 1) => {
    dispatch({ type: 'ADD_TO_CART', payload: { service, quantity } });
  };

  const removeFromCart = (serviceId) => {
    dispatch({ type: 'REMOVE_FROM_CART', payload: serviceId });
  };

  const updateCartQuantity = (serviceId, quantity) => {
    dispatch({ type: 'UPDATE_CART_QUANTITY', payload: { serviceId, quantity } });
  };

  const clearCart = () => {
    dispatch({ type: 'CLEAR_CART' });
  };

  const setSelectedAddress = (address) => {
    dispatch({ type: 'SET_SELECTED_ADDRESS', payload: address });
  };

  const setSelectedTimeSlot = (timeSlot) => {
    dispatch({ type: 'SET_SELECTED_TIME_SLOT', payload: timeSlot });
  };

  const setSelectedDate = (date) => {
    dispatch({ type: 'SET_SELECTED_DATE', payload: date });
  };

  const placeOrder = (paymentMethod) => {
    const cartTotal = state.cart.reduce(
      (sum, item) => sum + item.service.price * item.quantity,
      0
    );
    const deliveryFee = 2.99;
    const maxDays = Math.max(...state.cart.map((item) => item.service.estimatedDays));

    const estimatedDelivery = new Date();
    estimatedDelivery.setDate(estimatedDelivery.getDate() + maxDays + 1);

    const order = {
      items: [...state.cart],
      address: state.selectedAddress,
      pickupDate: state.selectedDate,
      pickupTimeSlot: state.selectedTimeSlot,
      paymentMethod,
      subtotal: cartTotal,
      deliveryFee,
      total: cartTotal + deliveryFee,
      estimatedDelivery: estimatedDelivery.toISOString(),
    };

    dispatch({ type: 'ADD_ORDER', payload: order });
    clearCart();
    return order;
  };

  const updateOrderStatus = (orderId, status, message) => {
    dispatch({
      type: 'UPDATE_ORDER_STATUS',
      payload: { orderId, status, message },
    });
  };

  const getCartTotal = () => {
    return state.cart.reduce(
      (sum, item) => sum + item.service.price * item.quantity,
      0
    );
  };

  const getCartItemCount = () => {
    return state.cart.reduce((sum, item) => sum + item.quantity, 0);
  };

  const value = {
    ...state,
    addToCart,
    removeFromCart,
    updateCartQuantity,
    clearCart,
    setSelectedAddress,
    setSelectedTimeSlot,
    setSelectedDate,
    placeOrder,
    updateOrderStatus,
    getCartTotal,
    getCartItemCount,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
}
