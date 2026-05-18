import React, { useState, useEffect, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  ActivityIndicator,
  TouchableOpacity,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { NativeStackScreenProps } from '@react-navigation/native-stack';
import { RootStackParamList } from '../navigation/AppNavigator';
import { RestaurantDetail, PlatformOfferSummary } from '../types';
import ApiService from '../services/api';
import OfferComparisonCard from '../components/OfferComparisonCard';
import ErrorState from '../components/ErrorState';
import {
  getBestDiscountLabel,
  getPlatformColor,
  getPlatformDisplayName,
} from '../utils/discount';
import { formatDistance } from '../utils/location';

type Props = NativeStackScreenProps<RootStackParamList, 'RestaurantDetail'>;

const PLATFORM_SLUGS = ['swiggy', 'zomato', 'eazydiner'] as const;

const RestaurantDetailScreen: React.FC<Props> = ({ navigation, route }) => {
  const { restaurantId, restaurantName } = route.params;

  const [restaurant, setRestaurant] = useState<RestaurantDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchDetail = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const detail = await ApiService.getRestaurantDetail(restaurantId);
      setRestaurant(detail);
    } catch (err) {
      const message =
        err instanceof Error ? err.message : 'Failed to load restaurant details';
      setError(message);
    } finally {
      setLoading(false);
    }
  }, [restaurantId]);

  useEffect(() => {
    fetchDetail();
  }, [fetchDetail]);

  const getPlatformSummary = (
    slug: string,
    summaries: PlatformOfferSummary[],
  ): PlatformOfferSummary | null => {
    return summaries.find(s => s.platform.slug === slug) ?? null;
  };

  const renderStars = (rating: number): string => {
    const stars = Math.round(rating * 2) / 2;
    return (
      '★'.repeat(Math.floor(stars)) +
      (stars % 1 !== 0 ? '½' : '') +
      '☆'.repeat(5 - Math.ceil(stars)) +
      ` ${rating.toFixed(1)}`
    );
  };

  if (loading) {
    return (
      <SafeAreaView style={styles.safeArea} edges={['top']}>
        <View style={styles.navBar}>
          <TouchableOpacity
            onPress={() => navigation.goBack()}
            style={styles.backButton}>
            <Text style={styles.backIcon}>←</Text>
          </TouchableOpacity>
          <Text style={styles.navTitle} numberOfLines={1}>
            {restaurantName}
          </Text>
          <View style={styles.navRight} />
        </View>
        <View style={styles.loadingContainer}>
          <ActivityIndicator size="large" color="#1A6B4A" />
          <Text style={styles.loadingText}>Loading details...</Text>
        </View>
      </SafeAreaView>
    );
  }

  if (error !== null || restaurant === null) {
    return (
      <SafeAreaView style={styles.safeArea} edges={['top']}>
        <View style={styles.navBar}>
          <TouchableOpacity
            onPress={() => navigation.goBack()}
            style={styles.backButton}>
            <Text style={styles.backIcon}>←</Text>
          </TouchableOpacity>
          <Text style={styles.navTitle} numberOfLines={1}>
            {restaurantName}
          </Text>
          <View style={styles.navRight} />
        </View>
        <ErrorState
          message={error ?? 'Restaurant not found'}
          onRetry={fetchDetail}
        />
      </SafeAreaView>
    );
  }

  const hasBestDeal =
    restaurant.best_discount_pct !== null && restaurant.best_discount_pct > 0;

  return (
    <SafeAreaView style={styles.safeArea} edges={['top']}>
      {/* Navigation bar */}
      <View style={styles.navBar}>
        <TouchableOpacity
          onPress={() => navigation.goBack()}
          style={styles.backButton}>
          <Text style={styles.backIcon}>←</Text>
        </TouchableOpacity>
        <Text style={styles.navTitle} numberOfLines={1}>
          {restaurant.name}
        </Text>
        <View style={styles.navRight} />
      </View>

      <ScrollView
        style={styles.scrollView}
        contentContainerStyle={styles.scrollContent}
        showsVerticalScrollIndicator={false}>
        {/* Restaurant Header Section */}
        <View style={styles.restaurantHeader}>
          <Text style={styles.restaurantName}>{restaurant.name}</Text>

          <View style={styles.metaRow}>
            <Text style={styles.locality}>{restaurant.locality}</Text>
            {restaurant.distance_km > 0 && (
              <Text style={styles.metaSeparator}> · </Text>
            )}
            {restaurant.distance_km > 0 && (
              <Text style={styles.distance}>
                📍 {formatDistance(restaurant.distance_km)}
              </Text>
            )}
          </View>

          <View style={styles.metaRow}>
            {restaurant.cuisine !== null && (
              <Text style={styles.cuisine}>{restaurant.cuisine}</Text>
            )}
            {restaurant.avg_rating !== null && restaurant.cuisine !== null && (
              <Text style={styles.metaSeparator}> · </Text>
            )}
            {restaurant.avg_rating !== null && (
              <Text style={styles.rating}>
                {renderStars(restaurant.avg_rating)}
              </Text>
            )}
          </View>

          {restaurant.address.length > 0 && (
            <Text style={styles.address} numberOfLines={2}>
              📌 {restaurant.address}
            </Text>
          )}

          {/* Best deal highlight */}
          {hasBestDeal && (
            <View style={styles.bestDealBanner}>
              <Text style={styles.bestDealEmoji}>🏆</Text>
              <View style={styles.bestDealTextContainer}>
                <Text style={styles.bestDealLabel}>Best Deal Available</Text>
                <Text style={styles.bestDealText}>
                  {getBestDiscountLabel(
                    restaurant.best_discount_pct,
                    restaurant.best_discount_platform,
                  )}
                </Text>
              </View>
            </View>
          )}
        </View>

        {/* Compare Section */}
        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Compare Dining Offers</Text>
          <Text style={styles.sectionSubtitle}>
            {restaurant.platform_count} platform
            {restaurant.platform_count !== 1 ? 's' : ''} available
          </Text>
        </View>

        {/* Platform cards */}
        {PLATFORM_SLUGS.map(slug => {
          const summary = getPlatformSummary(slug, restaurant.platform_summaries);
          if (summary !== null) {
            return (
              <OfferComparisonCard key={slug} platformSummary={summary} />
            );
          }

          const platformColor = getPlatformColor(slug);
          const platformName = getPlatformDisplayName(slug);
          return (
            <View
              key={slug}
              style={[
                styles.unavailableCard,
                { borderLeftColor: platformColor },
              ]}>
              <View style={styles.unavailableContent}>
                <View
                  style={[
                    styles.unavailableDot,
                    { backgroundColor: platformColor },
                  ]}
                />
                <Text
                  style={[styles.unavailableName, { color: platformColor }]}>
                  {platformName}
                </Text>
              </View>
              <Text style={styles.unavailableText}>
                Not available on {platformName}
              </Text>
            </View>
          );
        })}

        {/* Footer */}
        <Text style={styles.footerNote}>
          ℹ️ Offers are sourced from restaurant listing pages. Verify details
          on the platform before visiting.
        </Text>
      </ScrollView>
    </SafeAreaView>
  );
};

const styles = StyleSheet.create({
  safeArea: {
    flex: 1,
    backgroundColor: '#F5F5F5',
  },
  navBar: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFFFFF',
    paddingHorizontal: 8,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#F0F0F0',
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.06,
    shadowRadius: 4,
    elevation: 2,
  },
  backButton: {
    padding: 8,
    marginRight: 4,
  },
  backIcon: {
    fontSize: 22,
    color: '#1A6B4A',
    fontWeight: '700',
  },
  navTitle: {
    flex: 1,
    fontSize: 16,
    fontWeight: '700',
    color: '#1A1A2E',
  },
  navRight: {
    width: 40,
  },
  loadingContainer: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  loadingText: {
    marginTop: 12,
    fontSize: 14,
    color: '#666666',
  },
  scrollView: {
    flex: 1,
  },
  scrollContent: {
    paddingBottom: 40,
  },
  restaurantHeader: {
    backgroundColor: '#FFFFFF',
    padding: 20,
    marginBottom: 8,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.06,
    shadowRadius: 4,
    elevation: 2,
  },
  restaurantName: {
    fontSize: 24,
    fontWeight: '800',
    color: '#1A1A2E',
    marginBottom: 8,
    lineHeight: 30,
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 4,
    flexWrap: 'wrap',
  },
  locality: {
    fontSize: 14,
    color: '#666666',
  },
  metaSeparator: {
    fontSize: 14,
    color: '#CCCCCC',
  },
  distance: {
    fontSize: 13,
    color: '#1A6B4A',
    fontWeight: '600',
  },
  cuisine: {
    fontSize: 13,
    color: '#666666',
  },
  rating: {
    fontSize: 13,
    color: '#F5A623',
  },
  address: {
    fontSize: 12,
    color: '#999999',
    marginTop: 8,
    lineHeight: 18,
  },
  bestDealBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#FFF8E1',
    borderRadius: 12,
    padding: 14,
    marginTop: 14,
    borderWidth: 1,
    borderColor: '#FFE082',
  },
  bestDealEmoji: {
    fontSize: 28,
    marginRight: 12,
  },
  bestDealTextContainer: {
    flex: 1,
  },
  bestDealLabel: {
    fontSize: 11,
    fontWeight: '600',
    color: '#F5A623',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    marginBottom: 2,
  },
  bestDealText: {
    fontSize: 15,
    fontWeight: '700',
    color: '#E65100',
  },
  sectionHeader: {
    paddingHorizontal: 16,
    paddingVertical: 14,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '800',
    color: '#1A1A2E',
  },
  sectionSubtitle: {
    fontSize: 12,
    color: '#999999',
  },
  unavailableCard: {
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    marginHorizontal: 16,
    marginVertical: 8,
    padding: 16,
    borderLeftWidth: 4,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.04,
    shadowRadius: 4,
    elevation: 1,
    opacity: 0.6,
  },
  unavailableContent: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 6,
  },
  unavailableDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
    marginRight: 8,
  },
  unavailableName: {
    fontSize: 15,
    fontWeight: '700',
  },
  unavailableText: {
    fontSize: 13,
    color: '#AAAAAA',
    fontStyle: 'italic',
  },
  footerNote: {
    fontSize: 11,
    color: '#BBBBBB',
    textAlign: 'center',
    paddingHorizontal: 24,
    paddingTop: 20,
    lineHeight: 18,
  },
});

export default RestaurantDetailScreen;
