import React from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  StatusBar,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { COLORS, SHADOWS } from '../constants/colors';
import { Button } from '../components';

const STATUS_CONFIG = {
  confirmed: {
    color: COLORS.primary,
    icon: 'checkmark-circle',
    label: 'Order Confirmed',
    description: 'Your order has been confirmed and is being processed.',
  },
  pickup_scheduled: {
    color: COLORS.accent,
    icon: 'calendar',
    label: 'Pickup Scheduled',
    description: 'Driver will arrive at your location for pickup.',
  },
  picked_up: {
    color: COLORS.secondary,
    icon: 'car',
    label: 'Picked Up',
    description: 'Your items have been picked up for cleaning.',
  },
  processing: {
    color: COLORS.primaryLight,
    icon: 'sync',
    label: 'Processing',
    description: 'Your clothes are being professionally cleaned.',
  },
  ready: {
    color: COLORS.success,
    icon: 'checkmark-done',
    label: 'Ready for Delivery',
    description: 'Your items are clean and ready to be delivered.',
  },
  out_for_delivery: {
    color: COLORS.accent,
    icon: 'bicycle',
    label: 'Out for Delivery',
    description: 'Driver is on the way with your fresh clothes.',
  },
  delivered: {
    color: COLORS.success,
    icon: 'checkmark-done-circle',
    label: 'Delivered',
    description: 'Your order has been delivered successfully.',
  },
};

const ORDER_STEPS = [
  'confirmed',
  'pickup_scheduled',
  'picked_up',
  'processing',
  'ready',
  'out_for_delivery',
  'delivered',
];

export default function OrderDetailScreen({ navigation, route }) {
  const { order } = route.params;
  const statusConfig = STATUS_CONFIG[order.status] || STATUS_CONFIG.confirmed;
  const currentStepIndex = ORDER_STEPS.indexOf(order.status);

  const createdDate = new Date(order.createdAt);
  const estimatedDate = new Date(order.estimatedDelivery);
  const pickupDate = order.pickupDate ? new Date(order.pickupDate) : null;

  const formatDate = (date) => {
    return date.toLocaleDateString('en-US', {
      weekday: 'short',
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  };

  const formatTime = (date) => {
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  return (
    <View style={styles.container}>
      <StatusBar barStyle="dark-content" backgroundColor={COLORS.background} />

      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity
          style={styles.backButton}
          onPress={() => navigation.goBack()}
        >
          <Ionicons name="arrow-back" size={24} color={COLORS.text} />
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Order Details</Text>
        <TouchableOpacity style={styles.helpButton}>
          <Ionicons name="help-circle-outline" size={24} color={COLORS.text} />
        </TouchableOpacity>
      </View>

      <ScrollView showsVerticalScrollIndicator={false}>
        {/* Status Card */}
        <View style={styles.statusCard}>
          <View
            style={[
              styles.statusIconContainer,
              { backgroundColor: `${statusConfig.color}20` },
            ]}
          >
            <Ionicons
              name={statusConfig.icon}
              size={32}
              color={statusConfig.color}
            />
          </View>
          <Text style={styles.statusLabel}>{statusConfig.label}</Text>
          <Text style={styles.statusDescription}>{statusConfig.description}</Text>
          <View style={styles.orderIdContainer}>
            <Text style={styles.orderIdLabel}>Order ID:</Text>
            <Text style={styles.orderId}>{order.id}</Text>
          </View>
        </View>

        {/* Timeline */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Order Timeline</Text>
          <View style={styles.timeline}>
            {ORDER_STEPS.slice(0, 5).map((step, index) => {
              const config = STATUS_CONFIG[step];
              const isCompleted = index <= currentStepIndex;
              const isCurrent = index === currentStepIndex;

              return (
                <View key={step} style={styles.timelineItem}>
                  <View style={styles.timelineLeft}>
                    <View
                      style={[
                        styles.timelineDot,
                        isCompleted && styles.timelineDotCompleted,
                        isCurrent && styles.timelineDotCurrent,
                      ]}
                    >
                      {isCompleted && (
                        <Ionicons
                          name={isCurrent ? config.icon : 'checkmark'}
                          size={14}
                          color={COLORS.white}
                        />
                      )}
                    </View>
                    {index < 4 && (
                      <View
                        style={[
                          styles.timelineLine,
                          isCompleted && styles.timelineLineCompleted,
                        ]}
                      />
                    )}
                  </View>
                  <View style={styles.timelineContent}>
                    <Text
                      style={[
                        styles.timelineLabel,
                        isCompleted && styles.timelineLabelCompleted,
                      ]}
                    >
                      {config.label}
                    </Text>
                    {order.statusHistory?.find((h) => h.status === step) && (
                      <Text style={styles.timelineTime}>
                        {formatTime(
                          new Date(
                            order.statusHistory.find((h) => h.status === step)
                              .timestamp
                          )
                        )}
                      </Text>
                    )}
                  </View>
                </View>
              );
            })}
          </View>
        </View>

        {/* Delivery Estimate */}
        <View style={styles.section}>
          <View style={styles.estimateCard}>
            <Ionicons name="time" size={28} color={COLORS.secondary} />
            <View style={styles.estimateContent}>
              <Text style={styles.estimateLabel}>Estimated Delivery</Text>
              <Text style={styles.estimateDate}>{formatDate(estimatedDate)}</Text>
            </View>
          </View>
        </View>

        {/* Order Info */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Order Information</Text>
          <View style={styles.infoCard}>
            <View style={styles.infoRow}>
              <View style={styles.infoItem}>
                <Ionicons name="calendar-outline" size={20} color={COLORS.textSecondary} />
                <View style={styles.infoContent}>
                  <Text style={styles.infoLabel}>Ordered On</Text>
                  <Text style={styles.infoValue}>{formatDate(createdDate)}</Text>
                </View>
              </View>
            </View>
            {pickupDate && (
              <View style={styles.infoRow}>
                <View style={styles.infoItem}>
                  <Ionicons name="car-outline" size={20} color={COLORS.textSecondary} />
                  <View style={styles.infoContent}>
                    <Text style={styles.infoLabel}>Pickup</Text>
                    <Text style={styles.infoValue}>
                      {formatDate(pickupDate)} • {order.pickupTimeSlot?.time}
                    </Text>
                  </View>
                </View>
              </View>
            )}
            {order.address && (
              <View style={styles.infoRow}>
                <View style={styles.infoItem}>
                  <Ionicons name="location-outline" size={20} color={COLORS.textSecondary} />
                  <View style={styles.infoContent}>
                    <Text style={styles.infoLabel}>Address</Text>
                    <Text style={styles.infoValue}>{order.address.address}</Text>
                  </View>
                </View>
              </View>
            )}
          </View>
        </View>

        {/* Items */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Items ({order.items.length})</Text>
          <View style={styles.itemsCard}>
            {order.items.map((item, index) => (
              <View
                key={index}
                style={[
                  styles.itemRow,
                  index < order.items.length - 1 && styles.itemRowBorder,
                ]}
              >
                <View style={styles.itemIcon}>
                  <Ionicons
                    name={item.service.icon}
                    size={20}
                    color={COLORS.primary}
                  />
                </View>
                <View style={styles.itemInfo}>
                  <Text style={styles.itemName}>{item.service.name}</Text>
                  <Text style={styles.itemPrice}>
                    ${item.service.price.toFixed(2)} x {item.quantity}
                  </Text>
                </View>
                <Text style={styles.itemTotal}>
                  ${(item.service.price * item.quantity).toFixed(2)}
                </Text>
              </View>
            ))}
          </View>
        </View>

        {/* Payment Summary */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Payment Summary</Text>
          <View style={styles.paymentCard}>
            <View style={styles.paymentRow}>
              <Text style={styles.paymentLabel}>Subtotal</Text>
              <Text style={styles.paymentValue}>
                ${order.subtotal?.toFixed(2)}
              </Text>
            </View>
            <View style={styles.paymentRow}>
              <Text style={styles.paymentLabel}>Delivery Fee</Text>
              <Text style={styles.paymentValue}>
                ${order.deliveryFee?.toFixed(2)}
              </Text>
            </View>
            <View style={styles.paymentDivider} />
            <View style={styles.paymentRow}>
              <Text style={styles.totalLabel}>Total</Text>
              <Text style={styles.totalValue}>${order.total?.toFixed(2)}</Text>
            </View>
            <View style={styles.paymentMethod}>
              <Ionicons
                name={order.paymentMethod?.icon || 'card'}
                size={18}
                color={COLORS.textSecondary}
              />
              <Text style={styles.paymentMethodText}>
                Paid via {order.paymentMethod?.name || 'Card'}
              </Text>
            </View>
          </View>
        </View>

        {/* Actions */}
        <View style={styles.actionsSection}>
          <Button
            title="Need Help?"
            variant="outline"
            onPress={() => {}}
            icon={
              <Ionicons
                name="chatbubble-outline"
                size={18}
                color={COLORS.text}
                style={{ marginRight: 8 }}
              />
            }
            style={styles.helpActionButton}
          />
        </View>

        <View style={{ height: 40 }} />
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: COLORS.background,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingTop: 50,
    paddingBottom: 16,
    backgroundColor: COLORS.background,
  },
  backButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: COLORS.surface,
    justifyContent: 'center',
    alignItems: 'center',
    ...SHADOWS.small,
  },
  headerTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: COLORS.text,
  },
  helpButton: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: 'center',
    alignItems: 'center',
  },
  statusCard: {
    backgroundColor: COLORS.surface,
    marginHorizontal: 20,
    borderRadius: 20,
    padding: 24,
    alignItems: 'center',
    ...SHADOWS.medium,
  },
  statusIconContainer: {
    width: 72,
    height: 72,
    borderRadius: 36,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 16,
  },
  statusLabel: {
    fontSize: 20,
    fontWeight: '700',
    color: COLORS.text,
    marginBottom: 8,
  },
  statusDescription: {
    fontSize: 14,
    color: COLORS.textSecondary,
    textAlign: 'center',
    lineHeight: 20,
    marginBottom: 16,
  },
  orderIdContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.background,
    paddingHorizontal: 16,
    paddingVertical: 8,
    borderRadius: 20,
  },
  orderIdLabel: {
    fontSize: 13,
    color: COLORS.textSecondary,
    marginRight: 4,
  },
  orderId: {
    fontSize: 13,
    fontWeight: '600',
    color: COLORS.primary,
  },
  section: {
    paddingHorizontal: 20,
    marginTop: 24,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: COLORS.text,
    marginBottom: 12,
  },
  timeline: {
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    padding: 20,
    ...SHADOWS.small,
  },
  timelineItem: {
    flexDirection: 'row',
    minHeight: 50,
  },
  timelineLeft: {
    alignItems: 'center',
    width: 30,
  },
  timelineDot: {
    width: 24,
    height: 24,
    borderRadius: 12,
    backgroundColor: COLORS.border,
    justifyContent: 'center',
    alignItems: 'center',
  },
  timelineDotCompleted: {
    backgroundColor: COLORS.secondary,
  },
  timelineDotCurrent: {
    backgroundColor: COLORS.primary,
  },
  timelineLine: {
    flex: 1,
    width: 2,
    backgroundColor: COLORS.border,
    marginVertical: 4,
  },
  timelineLineCompleted: {
    backgroundColor: COLORS.secondary,
  },
  timelineContent: {
    flex: 1,
    marginLeft: 12,
    paddingBottom: 16,
  },
  timelineLabel: {
    fontSize: 14,
    color: COLORS.textSecondary,
  },
  timelineLabelCompleted: {
    color: COLORS.text,
    fontWeight: '500',
  },
  timelineTime: {
    fontSize: 12,
    color: COLORS.textLight,
    marginTop: 2,
  },
  estimateCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: `${COLORS.secondary}15`,
    borderRadius: 16,
    padding: 20,
  },
  estimateContent: {
    marginLeft: 16,
  },
  estimateLabel: {
    fontSize: 13,
    color: COLORS.textSecondary,
    marginBottom: 2,
  },
  estimateDate: {
    fontSize: 18,
    fontWeight: '700',
    color: COLORS.secondary,
  },
  infoCard: {
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    padding: 16,
    ...SHADOWS.small,
  },
  infoRow: {
    marginBottom: 16,
  },
  infoItem: {
    flexDirection: 'row',
    alignItems: 'flex-start',
  },
  infoContent: {
    marginLeft: 12,
    flex: 1,
  },
  infoLabel: {
    fontSize: 12,
    color: COLORS.textSecondary,
    marginBottom: 2,
  },
  infoValue: {
    fontSize: 14,
    color: COLORS.text,
    fontWeight: '500',
  },
  itemsCard: {
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    padding: 16,
    ...SHADOWS.small,
  },
  itemRow: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
  },
  itemRowBorder: {
    borderBottomWidth: 1,
    borderBottomColor: COLORS.border,
  },
  itemIcon: {
    width: 40,
    height: 40,
    borderRadius: 10,
    backgroundColor: `${COLORS.primary}15`,
    justifyContent: 'center',
    alignItems: 'center',
  },
  itemInfo: {
    flex: 1,
    marginLeft: 12,
  },
  itemName: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.text,
  },
  itemPrice: {
    fontSize: 12,
    color: COLORS.textSecondary,
    marginTop: 2,
  },
  itemTotal: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.text,
  },
  paymentCard: {
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    padding: 20,
    ...SHADOWS.small,
  },
  paymentRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  paymentLabel: {
    fontSize: 14,
    color: COLORS.textSecondary,
  },
  paymentValue: {
    fontSize: 14,
    fontWeight: '500',
    color: COLORS.text,
  },
  paymentDivider: {
    height: 1,
    backgroundColor: COLORS.border,
    marginVertical: 12,
  },
  totalLabel: {
    fontSize: 16,
    fontWeight: '600',
    color: COLORS.text,
  },
  totalValue: {
    fontSize: 20,
    fontWeight: '700',
    color: COLORS.primary,
  },
  paymentMethod: {
    flexDirection: 'row',
    alignItems: 'center',
    marginTop: 12,
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
  },
  paymentMethodText: {
    fontSize: 13,
    color: COLORS.textSecondary,
    marginLeft: 8,
  },
  actionsSection: {
    paddingHorizontal: 20,
    marginTop: 24,
  },
  helpActionButton: {
    width: '100%',
  },
});
