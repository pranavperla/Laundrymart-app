import React, { useState, useMemo } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  StatusBar,
  Alert,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { COLORS, SHADOWS } from '../constants/colors';
import { TIME_SLOTS } from '../constants/services';
import { Button } from '../components';
import { useApp } from '../context/AppContext';

export default function BookingScreen({ navigation }) {
  const {
    savedAddresses,
    selectedAddress,
    setSelectedAddress,
    selectedDate,
    setSelectedDate,
    selectedTimeSlot,
    setSelectedTimeSlot,
    cart,
    getCartTotal,
  } = useApp();

  const [activeSection, setActiveSection] = useState('address');

  // Generate next 7 days
  const dates = useMemo(() => {
    const result = [];
    const today = new Date();
    for (let i = 0; i < 7; i++) {
      const date = new Date(today);
      date.setDate(today.getDate() + i);
      result.push({
        date,
        day: date.toLocaleDateString('en-US', { weekday: 'short' }),
        dayNum: date.getDate(),
        month: date.toLocaleDateString('en-US', { month: 'short' }),
        isToday: i === 0,
      });
    }
    return result;
  }, []);

  const subtotal = getCartTotal();
  const deliveryFee = 2.99;
  const total = subtotal + deliveryFee;

  const canProceed = selectedAddress && selectedDate && selectedTimeSlot;

  const handleProceed = () => {
    if (!canProceed) {
      Alert.alert('Missing Information', 'Please select address, date, and time slot');
      return;
    }
    navigation.navigate('Payment');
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
        <Text style={styles.headerTitle}>Schedule Pickup</Text>
        <View style={styles.placeholder} />
      </View>

      <ScrollView showsVerticalScrollIndicator={false}>
        {/* Progress Steps */}
        <View style={styles.progressContainer}>
          {['Address', 'Date', 'Time', 'Payment'].map((step, index) => (
            <View key={step} style={styles.progressStep}>
              <View
                style={[
                  styles.progressCircle,
                  index <= ['address', 'date', 'time', 'payment'].indexOf(activeSection)
                    ? styles.progressCircleActive
                    : {},
                ]}
              >
                {index < ['address', 'date', 'time', 'payment'].indexOf(activeSection) ? (
                  <Ionicons name="checkmark" size={14} color={COLORS.white} />
                ) : (
                  <Text
                    style={[
                      styles.progressNumber,
                      index <= ['address', 'date', 'time', 'payment'].indexOf(activeSection)
                        ? styles.progressNumberActive
                        : {},
                    ]}
                  >
                    {index + 1}
                  </Text>
                )}
              </View>
              <Text
                style={[
                  styles.progressLabel,
                  index <= ['address', 'date', 'time', 'payment'].indexOf(activeSection)
                    ? styles.progressLabelActive
                    : {},
                ]}
              >
                {step}
              </Text>
              {index < 3 && (
                <View
                  style={[
                    styles.progressLine,
                    index < ['address', 'date', 'time', 'payment'].indexOf(activeSection)
                      ? styles.progressLineActive
                      : {},
                  ]}
                />
              )}
            </View>
          ))}
        </View>

        {/* Address Section */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Select Pickup Address</Text>
          {savedAddresses.map((addr) => (
            <TouchableOpacity
              key={addr.id}
              style={[
                styles.addressCard,
                selectedAddress?.id === addr.id && styles.addressCardSelected,
              ]}
              onPress={() => {
                setSelectedAddress(addr);
                setActiveSection('date');
              }}
            >
              <View style={styles.addressIcon}>
                <Ionicons
                  name={addr.label === 'Home' ? 'home' : 'business'}
                  size={20}
                  color={
                    selectedAddress?.id === addr.id
                      ? COLORS.primary
                      : COLORS.textSecondary
                  }
                />
              </View>
              <View style={styles.addressContent}>
                <Text style={styles.addressLabel}>{addr.label}</Text>
                <Text style={styles.addressText}>{addr.address}</Text>
              </View>
              {selectedAddress?.id === addr.id && (
                <Ionicons name="checkmark-circle" size={24} color={COLORS.primary} />
              )}
            </TouchableOpacity>
          ))}
          <TouchableOpacity style={styles.addAddressButton}>
            <Ionicons name="add-circle-outline" size={20} color={COLORS.primary} />
            <Text style={styles.addAddressText}>Add New Address</Text>
          </TouchableOpacity>
        </View>

        {/* Date Section */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Select Pickup Date</Text>
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.datesContainer}
          >
            {dates.map((item, index) => (
              <TouchableOpacity
                key={index}
                style={[
                  styles.dateCard,
                  selectedDate === item.date.toISOString() && styles.dateCardSelected,
                ]}
                onPress={() => {
                  setSelectedDate(item.date.toISOString());
                  setActiveSection('time');
                }}
              >
                <Text
                  style={[
                    styles.dateDay,
                    selectedDate === item.date.toISOString() && styles.dateDaySelected,
                  ]}
                >
                  {item.day}
                </Text>
                <Text
                  style={[
                    styles.dateNum,
                    selectedDate === item.date.toISOString() && styles.dateNumSelected,
                  ]}
                >
                  {item.dayNum}
                </Text>
                <Text
                  style={[
                    styles.dateMonth,
                    selectedDate === item.date.toISOString() && styles.dateMonthSelected,
                  ]}
                >
                  {item.month}
                </Text>
                {item.isToday && (
                  <View style={styles.todayBadge}>
                    <Text style={styles.todayText}>Today</Text>
                  </View>
                )}
              </TouchableOpacity>
            ))}
          </ScrollView>
        </View>

        {/* Time Section */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Select Time Slot</Text>
          <View style={styles.timeSlotsGrid}>
            {TIME_SLOTS.map((slot) => (
              <TouchableOpacity
                key={slot.id}
                style={[
                  styles.timeSlotCard,
                  !slot.available && styles.timeSlotDisabled,
                  selectedTimeSlot?.id === slot.id && styles.timeSlotSelected,
                ]}
                onPress={() => {
                  if (slot.available) {
                    setSelectedTimeSlot(slot);
                    setActiveSection('payment');
                  }
                }}
                disabled={!slot.available}
              >
                <Ionicons
                  name="time-outline"
                  size={18}
                  color={
                    selectedTimeSlot?.id === slot.id
                      ? COLORS.white
                      : !slot.available
                      ? COLORS.textLight
                      : COLORS.primary
                  }
                />
                <Text
                  style={[
                    styles.timeSlotText,
                    !slot.available && styles.timeSlotTextDisabled,
                    selectedTimeSlot?.id === slot.id && styles.timeSlotTextSelected,
                  ]}
                >
                  {slot.time}
                </Text>
                {!slot.available && (
                  <Text style={styles.unavailableText}>Unavailable</Text>
                )}
              </TouchableOpacity>
            ))}
          </View>
        </View>

        {/* Order Summary */}
        <View style={styles.section}>
          <View style={styles.summaryCard}>
            <Text style={styles.summaryTitle}>Booking Summary</Text>
            <View style={styles.summaryRow}>
              <Text style={styles.summaryLabel}>Items</Text>
              <Text style={styles.summaryValue}>
                {cart.reduce((sum, item) => sum + item.quantity, 0)} items
              </Text>
            </View>
            <View style={styles.summaryRow}>
              <Text style={styles.summaryLabel}>Subtotal</Text>
              <Text style={styles.summaryValue}>${subtotal.toFixed(2)}</Text>
            </View>
            <View style={styles.summaryRow}>
              <Text style={styles.summaryLabel}>Delivery Fee</Text>
              <Text style={styles.summaryValue}>${deliveryFee.toFixed(2)}</Text>
            </View>
            <View style={styles.divider} />
            <View style={styles.summaryRow}>
              <Text style={styles.totalLabel}>Total</Text>
              <Text style={styles.totalValue}>${total.toFixed(2)}</Text>
            </View>
          </View>
        </View>

        <View style={{ height: 120 }} />
      </ScrollView>

      {/* Bottom Actions */}
      <View style={styles.bottomActions}>
        <Button
          title="Continue to Payment"
          onPress={handleProceed}
          disabled={!canProceed}
          size="large"
          style={styles.proceedButton}
        />
      </View>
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
  placeholder: {
    width: 40,
  },
  progressContainer: {
    flexDirection: 'row',
    justifyContent: 'center',
    paddingHorizontal: 20,
    paddingVertical: 16,
  },
  progressStep: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  progressCircle: {
    width: 28,
    height: 28,
    borderRadius: 14,
    backgroundColor: COLORS.border,
    justifyContent: 'center',
    alignItems: 'center',
  },
  progressCircleActive: {
    backgroundColor: COLORS.primary,
  },
  progressNumber: {
    fontSize: 12,
    fontWeight: '600',
    color: COLORS.textSecondary,
  },
  progressNumberActive: {
    color: COLORS.white,
  },
  progressLabel: {
    fontSize: 11,
    color: COLORS.textSecondary,
    marginLeft: 4,
    marginRight: 4,
  },
  progressLabelActive: {
    color: COLORS.primary,
    fontWeight: '600',
  },
  progressLine: {
    width: 20,
    height: 2,
    backgroundColor: COLORS.border,
  },
  progressLineActive: {
    backgroundColor: COLORS.primary,
  },
  section: {
    paddingHorizontal: 20,
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: COLORS.text,
    marginBottom: 12,
  },
  addressCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
    borderWidth: 2,
    borderColor: 'transparent',
    ...SHADOWS.small,
  },
  addressCardSelected: {
    borderColor: COLORS.primary,
    backgroundColor: `${COLORS.primary}08`,
  },
  addressIcon: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: COLORS.background,
    justifyContent: 'center',
    alignItems: 'center',
  },
  addressContent: {
    flex: 1,
    marginLeft: 12,
  },
  addressLabel: {
    fontSize: 15,
    fontWeight: '600',
    color: COLORS.text,
    marginBottom: 2,
  },
  addressText: {
    fontSize: 13,
    color: COLORS.textSecondary,
  },
  addAddressButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 14,
    borderRadius: 12,
    borderWidth: 1,
    borderStyle: 'dashed',
    borderColor: COLORS.primary,
  },
  addAddressText: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.primary,
    marginLeft: 8,
  },
  datesContainer: {
    paddingRight: 20,
  },
  dateCard: {
    width: 72,
    paddingVertical: 12,
    paddingHorizontal: 8,
    borderRadius: 16,
    backgroundColor: COLORS.surface,
    alignItems: 'center',
    marginRight: 12,
    ...SHADOWS.small,
  },
  dateCardSelected: {
    backgroundColor: COLORS.primary,
  },
  dateDay: {
    fontSize: 12,
    color: COLORS.textSecondary,
    marginBottom: 4,
  },
  dateDaySelected: {
    color: 'rgba(255,255,255,0.8)',
  },
  dateNum: {
    fontSize: 22,
    fontWeight: '700',
    color: COLORS.text,
    marginBottom: 2,
  },
  dateNumSelected: {
    color: COLORS.white,
  },
  dateMonth: {
    fontSize: 12,
    color: COLORS.textSecondary,
  },
  dateMonthSelected: {
    color: 'rgba(255,255,255,0.8)',
  },
  todayBadge: {
    position: 'absolute',
    top: -6,
    backgroundColor: COLORS.accent,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 8,
  },
  todayText: {
    fontSize: 9,
    fontWeight: '600',
    color: COLORS.white,
  },
  timeSlotsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
  },
  timeSlotCard: {
    width: '48%',
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    borderRadius: 12,
    padding: 14,
    marginBottom: 12,
    borderWidth: 2,
    borderColor: 'transparent',
    ...SHADOWS.small,
  },
  timeSlotDisabled: {
    backgroundColor: COLORS.background,
    opacity: 0.6,
  },
  timeSlotSelected: {
    backgroundColor: COLORS.primary,
    borderColor: COLORS.primary,
  },
  timeSlotText: {
    fontSize: 12,
    fontWeight: '500',
    color: COLORS.text,
    marginLeft: 8,
  },
  timeSlotTextDisabled: {
    color: COLORS.textLight,
  },
  timeSlotTextSelected: {
    color: COLORS.white,
  },
  unavailableText: {
    position: 'absolute',
    right: 8,
    fontSize: 9,
    color: COLORS.textLight,
  },
  summaryCard: {
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    padding: 20,
    ...SHADOWS.small,
  },
  summaryTitle: {
    fontSize: 16,
    fontWeight: '700',
    color: COLORS.text,
    marginBottom: 16,
  },
  summaryRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  summaryLabel: {
    fontSize: 14,
    color: COLORS.textSecondary,
  },
  summaryValue: {
    fontSize: 14,
    fontWeight: '500',
    color: COLORS.text,
  },
  divider: {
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
  bottomActions: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    backgroundColor: COLORS.surface,
    paddingHorizontal: 20,
    paddingVertical: 16,
    paddingBottom: 32,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
    ...SHADOWS.large,
  },
  proceedButton: {
    width: '100%',
  },
});
