import React from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  Image,
  StatusBar,
} from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { COLORS, SHADOWS } from '../constants/colors';
import { SERVICES, CATEGORIES } from '../constants/services';
import { useApp } from '../context/AppContext';

export default function HomeScreen({ navigation }) {
  const { user, getCartItemCount } = useApp();
  const cartCount = getCartItemCount();

  const quickServices = SERVICES.slice(0, 4);
  const popularServices = SERVICES.filter((s) => s.badge === 'Popular' || s.badge === 'Fast');

  return (
    <View style={styles.container}>
      <StatusBar barStyle="dark-content" backgroundColor={COLORS.background} />

      {/* Header */}
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <Text style={styles.greeting}>Hello,</Text>
          <Text style={styles.userName}>{user.name.split(' ')[0]} 👋</Text>
        </View>
        <View style={styles.headerRight}>
          <TouchableOpacity
            style={styles.iconButton}
            onPress={() => navigation.navigate('Cart')}
          >
            <Ionicons name="cart-outline" size={24} color={COLORS.text} />
            {cartCount > 0 && (
              <View style={styles.badge}>
                <Text style={styles.badgeText}>{cartCount}</Text>
              </View>
            )}
          </TouchableOpacity>
        </View>
      </View>

      <ScrollView showsVerticalScrollIndicator={false}>
        {/* Address Bar */}
        <TouchableOpacity style={styles.addressBar}>
          <Ionicons name="location" size={20} color={COLORS.primary} />
          <View style={styles.addressContent}>
            <Text style={styles.addressLabel}>Pickup Location</Text>
            <Text style={styles.addressText} numberOfLines={1}>
              {user.address}
            </Text>
          </View>
          <Ionicons name="chevron-down" size={20} color={COLORS.textSecondary} />
        </TouchableOpacity>

        {/* Banner */}
        <View style={styles.banner}>
          <View style={styles.bannerContent}>
            <Text style={styles.bannerTitle}>Fresh & Clean</Text>
            <Text style={styles.bannerSubtitle}>
              Get 20% off on your first order
            </Text>
            <TouchableOpacity
              style={styles.bannerButton}
              onPress={() => navigation.navigate('Services')}
            >
              <Text style={styles.bannerButtonText}>Order Now</Text>
            </TouchableOpacity>
          </View>
          <View style={styles.bannerImageContainer}>
            <Ionicons name="shirt" size={80} color={COLORS.white} />
          </View>
        </View>

        {/* Categories */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Categories</Text>
          <ScrollView
            horizontal
            showsHorizontalScrollIndicator={false}
            contentContainerStyle={styles.categoriesContainer}
          >
            {CATEGORIES.map((category) => (
              <TouchableOpacity
                key={category.id}
                style={styles.categoryCard}
                onPress={() =>
                  navigation.navigate('Services', { category: category.id })
                }
              >
                <View style={styles.categoryIcon}>
                  <Ionicons name={category.icon} size={24} color={COLORS.primary} />
                </View>
                <Text style={styles.categoryName}>{category.name}</Text>
              </TouchableOpacity>
            ))}
          </ScrollView>
        </View>

        {/* Quick Services */}
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>Quick Services</Text>
            <TouchableOpacity onPress={() => navigation.navigate('Services')}>
              <Text style={styles.seeAll}>See All</Text>
            </TouchableOpacity>
          </View>
          <View style={styles.servicesGrid}>
            {quickServices.map((service) => (
              <TouchableOpacity
                key={service.id}
                style={styles.quickServiceCard}
                onPress={() =>
                  navigation.navigate('ServiceDetail', { service })
                }
              >
                <View style={styles.quickServiceIcon}>
                  <Ionicons name={service.icon} size={28} color={COLORS.primary} />
                </View>
                <Text style={styles.quickServiceName}>{service.name}</Text>
                <Text style={styles.quickServicePrice}>
                  From ${service.price.toFixed(2)}
                </Text>
              </TouchableOpacity>
            ))}
          </View>
        </View>

        {/* Popular Services */}
        <View style={styles.section}>
          <View style={styles.sectionHeader}>
            <Text style={styles.sectionTitle}>Popular Services</Text>
          </View>
          {popularServices.map((service) => (
            <TouchableOpacity
              key={service.id}
              style={styles.popularCard}
              onPress={() => navigation.navigate('ServiceDetail', { service })}
            >
              <View style={styles.popularIcon}>
                <Ionicons name={service.icon} size={24} color={COLORS.white} />
              </View>
              <View style={styles.popularContent}>
                <View style={styles.popularHeader}>
                  <Text style={styles.popularName}>{service.name}</Text>
                  {service.badge && (
                    <View style={styles.popularBadge}>
                      <Text style={styles.popularBadgeText}>{service.badge}</Text>
                    </View>
                  )}
                </View>
                <Text style={styles.popularDesc}>{service.description}</Text>
                <Text style={styles.popularPrice}>
                  ${service.price.toFixed(2)} {service.unit}
                </Text>
              </View>
              <Ionicons name="chevron-forward" size={20} color={COLORS.textSecondary} />
            </TouchableOpacity>
          ))}
        </View>

        {/* How It Works */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>How It Works</Text>
          <View style={styles.stepsContainer}>
            {[
              { icon: 'calendar', title: 'Schedule', desc: 'Pick your date & time' },
              { icon: 'car', title: 'Pickup', desc: 'We collect your items' },
              { icon: 'sparkles', title: 'Clean', desc: 'Expert cleaning' },
              { icon: 'gift', title: 'Deliver', desc: 'Fresh clothes delivered' },
            ].map((step, index) => (
              <View key={index} style={styles.step}>
                <View style={styles.stepIconContainer}>
                  <Ionicons name={step.icon} size={24} color={COLORS.white} />
                </View>
                <Text style={styles.stepTitle}>{step.title}</Text>
                <Text style={styles.stepDesc}>{step.desc}</Text>
              </View>
            ))}
          </View>
        </View>

        <View style={{ height: 20 }} />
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
  headerLeft: {},
  greeting: {
    fontSize: 14,
    color: COLORS.textSecondary,
  },
  userName: {
    fontSize: 22,
    fontWeight: '700',
    color: COLORS.text,
  },
  headerRight: {
    flexDirection: 'row',
  },
  iconButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: COLORS.surface,
    justifyContent: 'center',
    alignItems: 'center',
    ...SHADOWS.small,
  },
  badge: {
    position: 'absolute',
    top: -4,
    right: -4,
    backgroundColor: COLORS.error,
    width: 20,
    height: 20,
    borderRadius: 10,
    justifyContent: 'center',
    alignItems: 'center',
  },
  badgeText: {
    color: COLORS.white,
    fontSize: 11,
    fontWeight: '600',
  },
  addressBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    marginHorizontal: 20,
    padding: 14,
    borderRadius: 12,
    ...SHADOWS.small,
  },
  addressContent: {
    flex: 1,
    marginLeft: 10,
  },
  addressLabel: {
    fontSize: 11,
    color: COLORS.textSecondary,
    marginBottom: 2,
  },
  addressText: {
    fontSize: 14,
    color: COLORS.text,
    fontWeight: '500',
  },
  banner: {
    flexDirection: 'row',
    backgroundColor: COLORS.primary,
    marginHorizontal: 20,
    marginTop: 20,
    borderRadius: 20,
    padding: 20,
    overflow: 'hidden',
  },
  bannerContent: {
    flex: 1,
  },
  bannerTitle: {
    fontSize: 24,
    fontWeight: '700',
    color: COLORS.white,
    marginBottom: 4,
  },
  bannerSubtitle: {
    fontSize: 14,
    color: 'rgba(255,255,255,0.8)',
    marginBottom: 16,
  },
  bannerButton: {
    backgroundColor: COLORS.white,
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 20,
    alignSelf: 'flex-start',
  },
  bannerButtonText: {
    color: COLORS.primary,
    fontWeight: '600',
    fontSize: 14,
  },
  bannerImageContainer: {
    justifyContent: 'center',
    alignItems: 'center',
    opacity: 0.3,
  },
  section: {
    marginTop: 24,
    paddingHorizontal: 20,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '700',
    color: COLORS.text,
    marginBottom: 16,
  },
  seeAll: {
    fontSize: 14,
    color: COLORS.primary,
    fontWeight: '600',
    marginBottom: 16,
  },
  categoriesContainer: {
    paddingRight: 20,
  },
  categoryCard: {
    alignItems: 'center',
    marginRight: 16,
  },
  categoryIcon: {
    width: 64,
    height: 64,
    borderRadius: 20,
    backgroundColor: `${COLORS.primary}15`,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 8,
  },
  categoryName: {
    fontSize: 12,
    color: COLORS.text,
    fontWeight: '500',
  },
  servicesGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
  },
  quickServiceCard: {
    width: '48%',
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    padding: 16,
    marginBottom: 12,
    ...SHADOWS.small,
  },
  quickServiceIcon: {
    width: 52,
    height: 52,
    borderRadius: 14,
    backgroundColor: `${COLORS.primary}15`,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 12,
  },
  quickServiceName: {
    fontSize: 15,
    fontWeight: '600',
    color: COLORS.text,
    marginBottom: 4,
  },
  quickServicePrice: {
    fontSize: 13,
    color: COLORS.textSecondary,
  },
  popularCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    borderRadius: 16,
    padding: 14,
    marginBottom: 12,
    ...SHADOWS.small,
  },
  popularIcon: {
    width: 48,
    height: 48,
    borderRadius: 12,
    backgroundColor: COLORS.primary,
    justifyContent: 'center',
    alignItems: 'center',
  },
  popularContent: {
    flex: 1,
    marginLeft: 12,
  },
  popularHeader: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  popularName: {
    fontSize: 15,
    fontWeight: '600',
    color: COLORS.text,
  },
  popularBadge: {
    backgroundColor: COLORS.accent,
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 6,
    marginLeft: 8,
  },
  popularBadgeText: {
    fontSize: 10,
    fontWeight: '600',
    color: COLORS.white,
  },
  popularDesc: {
    fontSize: 12,
    color: COLORS.textSecondary,
    marginTop: 2,
  },
  popularPrice: {
    fontSize: 13,
    fontWeight: '600',
    color: COLORS.primary,
    marginTop: 4,
  },
  stepsContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  step: {
    alignItems: 'center',
    width: '23%',
  },
  stepIconContainer: {
    width: 52,
    height: 52,
    borderRadius: 16,
    backgroundColor: COLORS.secondary,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 8,
  },
  stepTitle: {
    fontSize: 12,
    fontWeight: '600',
    color: COLORS.text,
    marginBottom: 2,
  },
  stepDesc: {
    fontSize: 10,
    color: COLORS.textSecondary,
    textAlign: 'center',
  },
});
