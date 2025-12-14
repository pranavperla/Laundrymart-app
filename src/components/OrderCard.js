import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { COLORS, SHADOWS } from '../constants/colors';

const STATUS_CONFIG = {
  confirmed: {
    color: COLORS.primary,
    icon: 'checkmark-circle',
    label: 'Confirmed',
  },
  pickup_scheduled: {
    color: COLORS.accent,
    icon: 'calendar',
    label: 'Pickup Scheduled',
  },
  picked_up: {
    color: COLORS.secondary,
    icon: 'car',
    label: 'Picked Up',
  },
  processing: {
    color: COLORS.primaryLight,
    icon: 'sync',
    label: 'Processing',
  },
  ready: {
    color: COLORS.success,
    icon: 'checkmark-done',
    label: 'Ready for Delivery',
  },
  out_for_delivery: {
    color: COLORS.accent,
    icon: 'bicycle',
    label: 'Out for Delivery',
  },
  delivered: {
    color: COLORS.success,
    icon: 'checkmark-done-circle',
    label: 'Delivered',
  },
};

export default function OrderCard({ order, onPress }) {
  const statusConfig = STATUS_CONFIG[order.status] || STATUS_CONFIG.confirmed;
  const createdDate = new Date(order.createdAt);
  const estimatedDate = new Date(order.estimatedDelivery);

  const formatDate = (date) => {
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  };

  return (
    <TouchableOpacity style={styles.card} onPress={onPress} activeOpacity={0.7}>
      <View style={styles.header}>
        <Text style={styles.orderId}>{order.id}</Text>
        <View style={[styles.statusBadge, { backgroundColor: `${statusConfig.color}20` }]}>
          <Ionicons name={statusConfig.icon} size={14} color={statusConfig.color} />
          <Text style={[styles.statusText, { color: statusConfig.color }]}>
            {statusConfig.label}
          </Text>
        </View>
      </View>

      <View style={styles.itemsPreview}>
        {order.items.slice(0, 3).map((item, index) => (
          <View key={index} style={styles.itemChip}>
            <Text style={styles.itemChipText}>
              {item.service.name} x{item.quantity}
            </Text>
          </View>
        ))}
        {order.items.length > 3 && (
          <View style={styles.moreChip}>
            <Text style={styles.moreChipText}>+{order.items.length - 3} more</Text>
          </View>
        )}
      </View>

      <View style={styles.divider} />

      <View style={styles.footer}>
        <View style={styles.dateInfo}>
          <Ionicons name="calendar-outline" size={14} color={COLORS.textSecondary} />
          <Text style={styles.dateText}>Ordered: {formatDate(createdDate)}</Text>
        </View>
        <View style={styles.dateInfo}>
          <Ionicons name="time-outline" size={14} color={COLORS.secondary} />
          <Text style={[styles.dateText, { color: COLORS.secondary }]}>
            Est. Delivery: {formatDate(estimatedDate)}
          </Text>
        </View>
      </View>

      <View style={styles.totalContainer}>
        <Text style={styles.totalLabel}>Total</Text>
        <Text style={styles.totalAmount}>${order.total.toFixed(2)}</Text>
      </View>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  card: {
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    padding: 16,
    marginHorizontal: 16,
    marginVertical: 8,
    ...SHADOWS.medium,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  orderId: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.text,
  },
  statusBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 12,
  },
  statusText: {
    fontSize: 12,
    fontWeight: '600',
    marginLeft: 4,
  },
  itemsPreview: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    marginBottom: 12,
  },
  itemChip: {
    backgroundColor: COLORS.background,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 8,
    marginRight: 8,
    marginBottom: 4,
  },
  itemChipText: {
    fontSize: 12,
    color: COLORS.textSecondary,
  },
  moreChip: {
    backgroundColor: `${COLORS.primary}15`,
    paddingHorizontal: 10,
    paddingVertical: 4,
    borderRadius: 8,
    marginBottom: 4,
  },
  moreChipText: {
    fontSize: 12,
    color: COLORS.primary,
  },
  divider: {
    height: 1,
    backgroundColor: COLORS.border,
    marginVertical: 12,
  },
  footer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  dateInfo: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  dateText: {
    fontSize: 12,
    color: COLORS.textSecondary,
    marginLeft: 4,
  },
  totalContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
  },
  totalLabel: {
    fontSize: 14,
    color: COLORS.textSecondary,
  },
  totalAmount: {
    fontSize: 18,
    fontWeight: '700',
    color: COLORS.primary,
  },
});
