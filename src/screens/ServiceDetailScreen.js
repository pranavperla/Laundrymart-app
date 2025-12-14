import React, { useState } from 'react';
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
import { useApp } from '../context/AppContext';

export default function ServiceDetailScreen({ navigation, route }) {
  const { service } = route.params;
  const { addToCart, cart } = useApp();
  const [quantity, setQuantity] = useState(1);

  const cartItem = cart.find((item) => item.service.id === service.id);
  const currentQuantity = cartItem ? cartItem.quantity : 0;

  const handleAddToCart = () => {
    addToCart(service, quantity);
    navigation.goBack();
  };

  const incrementQuantity = () => setQuantity((q) => q + 1);
  const decrementQuantity = () => setQuantity((q) => Math.max(1, q - 1));

  const totalPrice = service.price * quantity;

  return (
    <View style={styles.container}>
      <StatusBar barStyle="light-content" backgroundColor={COLORS.primary} />

      {/* Header */}
      <View style={styles.header}>
        <TouchableOpacity
          style={styles.backButton}
          onPress={() => navigation.goBack()}
        >
          <Ionicons name="arrow-back" size={24} color={COLORS.white} />
        </TouchableOpacity>
        <View style={styles.iconContainer}>
          <Ionicons name={service.icon} size={64} color={COLORS.white} />
        </View>
        {service.badge && (
          <View style={styles.badge}>
            <Text style={styles.badgeText}>{service.badge}</Text>
          </View>
        )}
      </View>

      <ScrollView style={styles.content} showsVerticalScrollIndicator={false}>
        <View style={styles.mainInfo}>
          <Text style={styles.serviceName}>{service.name}</Text>
          <Text style={styles.description}>{service.description}</Text>

          <View style={styles.priceRow}>
            <View>
              <Text style={styles.priceLabel}>Price</Text>
              <Text style={styles.price}>
                ${service.price.toFixed(2)}{' '}
                <Text style={styles.unit}>{service.unit}</Text>
              </Text>
            </View>
            <View style={styles.estimateBox}>
              <Ionicons name="time" size={20} color={COLORS.secondary} />
              <Text style={styles.estimateText}>
                {service.estimatedDays === 0
                  ? 'Same Day'
                  : `${service.estimatedDays} Day${service.estimatedDays > 1 ? 's' : ''}`}
              </Text>
            </View>
          </View>
        </View>

        {/* Features */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>What's Included</Text>
          <View style={styles.featuresGrid}>
            {[
              { icon: 'checkmark-circle', text: 'Professional cleaning' },
              { icon: 'leaf', text: 'Eco-friendly products' },
              { icon: 'shield-checkmark', text: 'Quality guarantee' },
              { icon: 'car', text: 'Free pickup & delivery' },
            ].map((feature, index) => (
              <View key={index} style={styles.featureItem}>
                <Ionicons name={feature.icon} size={22} color={COLORS.secondary} />
                <Text style={styles.featureText}>{feature.text}</Text>
              </View>
            ))}
          </View>
        </View>

        {/* Process */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>How It Works</Text>
          <View style={styles.processList}>
            {[
              { step: '1', title: 'Schedule Pickup', desc: 'Choose convenient time' },
              { step: '2', title: 'We Collect', desc: 'Driver picks up items' },
              { step: '3', title: 'Expert Care', desc: 'Professional cleaning' },
              { step: '4', title: 'Delivery', desc: 'Items returned fresh' },
            ].map((item, index) => (
              <View key={index} style={styles.processItem}>
                <View style={styles.stepCircle}>
                  <Text style={styles.stepNumber}>{item.step}</Text>
                </View>
                <View style={styles.processContent}>
                  <Text style={styles.processTitle}>{item.title}</Text>
                  <Text style={styles.processDesc}>{item.desc}</Text>
                </View>
                {index < 3 && <View style={styles.processLine} />}
              </View>
            ))}
          </View>
        </View>

        {currentQuantity > 0 && (
          <View style={styles.inCartBanner}>
            <Ionicons name="cart" size={20} color={COLORS.primary} />
            <Text style={styles.inCartText}>
              {currentQuantity} already in cart
            </Text>
          </View>
        )}

        <View style={{ height: 120 }} />
      </ScrollView>

      {/* Bottom Actions */}
      <View style={styles.bottomActions}>
        <View style={styles.quantitySelector}>
          <TouchableOpacity
            style={styles.quantityButton}
            onPress={decrementQuantity}
          >
            <Ionicons name="remove" size={20} color={COLORS.primary} />
          </TouchableOpacity>
          <Text style={styles.quantityText}>{quantity}</Text>
          <TouchableOpacity
            style={styles.quantityButton}
            onPress={incrementQuantity}
          >
            <Ionicons name="add" size={20} color={COLORS.primary} />
          </TouchableOpacity>
        </View>
        <View style={styles.addToCartButton}>
          <Button
            title={`Add to Cart - $${totalPrice.toFixed(2)}`}
            onPress={handleAddToCart}
            size="large"
          />
        </View>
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
    backgroundColor: COLORS.primary,
    paddingTop: 50,
    paddingBottom: 40,
    alignItems: 'center',
    borderBottomLeftRadius: 30,
    borderBottomRightRadius: 30,
  },
  backButton: {
    position: 'absolute',
    top: 50,
    left: 20,
    width: 40,
    height: 40,
    borderRadius: 20,
    backgroundColor: 'rgba(255,255,255,0.2)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  iconContainer: {
    width: 120,
    height: 120,
    borderRadius: 60,
    backgroundColor: 'rgba(255,255,255,0.2)',
    justifyContent: 'center',
    alignItems: 'center',
  },
  badge: {
    position: 'absolute',
    top: 60,
    right: 20,
    backgroundColor: COLORS.accent,
    paddingHorizontal: 12,
    paddingVertical: 4,
    borderRadius: 12,
  },
  badgeText: {
    color: COLORS.white,
    fontSize: 12,
    fontWeight: '600',
  },
  content: {
    flex: 1,
    marginTop: -20,
  },
  mainInfo: {
    backgroundColor: COLORS.surface,
    marginHorizontal: 20,
    borderRadius: 20,
    padding: 20,
    ...SHADOWS.medium,
  },
  serviceName: {
    fontSize: 24,
    fontWeight: '700',
    color: COLORS.text,
    marginBottom: 8,
  },
  description: {
    fontSize: 15,
    color: COLORS.textSecondary,
    lineHeight: 22,
    marginBottom: 16,
  },
  priceRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
  },
  priceLabel: {
    fontSize: 12,
    color: COLORS.textSecondary,
    marginBottom: 2,
  },
  price: {
    fontSize: 28,
    fontWeight: '700',
    color: COLORS.primary,
  },
  unit: {
    fontSize: 14,
    fontWeight: '400',
    color: COLORS.textSecondary,
  },
  estimateBox: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: `${COLORS.secondary}15`,
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: 12,
  },
  estimateText: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.secondary,
    marginLeft: 6,
  },
  section: {
    padding: 20,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: COLORS.text,
    marginBottom: 16,
  },
  featuresGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
  },
  featureItem: {
    flexDirection: 'row',
    alignItems: 'center',
    width: '50%',
    marginBottom: 16,
  },
  featureText: {
    fontSize: 14,
    color: COLORS.textSecondary,
    marginLeft: 8,
  },
  processList: {},
  processItem: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    marginBottom: 16,
    position: 'relative',
  },
  stepCircle: {
    width: 32,
    height: 32,
    borderRadius: 16,
    backgroundColor: COLORS.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  stepNumber: {
    fontSize: 14,
    fontWeight: '700',
    color: COLORS.white,
  },
  processContent: {
    marginLeft: 12,
    flex: 1,
  },
  processTitle: {
    fontSize: 15,
    fontWeight: '600',
    color: COLORS.text,
  },
  processDesc: {
    fontSize: 13,
    color: COLORS.textSecondary,
    marginTop: 2,
  },
  processLine: {
    position: 'absolute',
    left: 15,
    top: 36,
    width: 2,
    height: 24,
    backgroundColor: COLORS.border,
  },
  inCartBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: `${COLORS.primary}15`,
    marginHorizontal: 20,
    padding: 12,
    borderRadius: 12,
  },
  inCartText: {
    fontSize: 14,
    fontWeight: '600',
    color: COLORS.primary,
    marginLeft: 8,
  },
  bottomActions: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    paddingHorizontal: 20,
    paddingVertical: 16,
    paddingBottom: 32,
    borderTopWidth: 1,
    borderTopColor: COLORS.border,
    ...SHADOWS.large,
  },
  quantitySelector: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.background,
    borderRadius: 12,
    padding: 4,
    marginRight: 16,
  },
  quantityButton: {
    width: 36,
    height: 36,
    borderRadius: 10,
    backgroundColor: COLORS.surface,
    justifyContent: 'center',
    alignItems: 'center',
  },
  quantityText: {
    fontSize: 18,
    fontWeight: '600',
    color: COLORS.text,
    marginHorizontal: 16,
  },
  addToCartButton: {
    flex: 1,
  },
});
