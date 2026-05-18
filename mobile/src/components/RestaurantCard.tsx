import React from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
} from 'react-native';
import { RestaurantNearbyItem, DiningOffer } from '../types';
import {
  formatDistance,
} from '../utils/location';
import {
  getBestDiscountLabel,
  getPlatformColor,
  getPlatformDisplayName,
  formatDiscount,
} from '../utils/discount';
import PlatformBadge from './PlatformBadge';

interface RestaurantCardProps {
  restaurant: RestaurantNearbyItem;
  onPress: () => void;
}

const StarRating: React.FC<{ rating: number }> = ({ rating }) => {
  const stars = Math.round(rating * 2) / 2;
  return (
    <Text style={styles.rating}>
      {'★'.repeat(Math.floor(stars))}
      {stars % 1 !== 0 ? '½' : ''}
      {'☆'.repeat(5 - Math.ceil(stars))}
      {' '}
      {rating.toFixed(1)}
    </Text>
  );
};

const RestaurantCard: React.FC<RestaurantCardProps> = ({
  restaurant,
  onPress,
}) => {
  const hasBestDeal =
    restaurant.best_discount_pct !== null &&
    restaurant.best_discount_pct > 0;

  return (
    <TouchableOpacity
      style={styles.card}
      onPress={onPress}
      activeOpacity={0.85}>
      {/* Top row */}
      <View style={styles.topRow}>
        <Text style={styles.restaurantName} numberOfLines={1}>
          {restaurant.name}
        </Text>
        <View style={styles.distanceBadge}>
          <Text style={styles.distanceText}>
            📍 {formatDistance(restaurant.distance_km)}
          </Text>
        </View>
      </View>

      {/* Second row */}
      <View style={styles.metaRow}>
        <Text style={styles.locality} numberOfLines={1}>
          {restaurant.locality}
        </Text>
        {restaurant.cuisine !== null && (
          <>
            <Text style={styles.separator}> · </Text>
            <Text style={styles.cuisine} numberOfLines={1}>
              {restaurant.cuisine}
            </Text>
          </>
        )}
        {restaurant.avg_rating !== null && (
          <>
            <Text style={styles.separator}> · </Text>
            <StarRating rating={restaurant.avg_rating} />
          </>
        )}
      </View>

      {/* Best discount banner */}
      {hasBestDeal && (
        <View style={styles.bestDealBanner}>
          <Text style={styles.bestDealText}>
            🏆{' '}
            {getBestDiscountLabel(
              restaurant.best_discount_pct,
              restaurant.best_discount_platform,
            )}
          </Text>
        </View>
      )}

      {/* Platform badges */}
      {restaurant.platform_summaries.length > 0 && (
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          style={styles.badgesScroll}
          contentContainerStyle={styles.badgesContainer}>
          {restaurant.platform_summaries.map(summary => {
            const bestOffer: DiningOffer | undefined = summary.offers.find(
              o => o.is_best_deal,
            ) ?? summary.offers[0];
            const discountText = bestOffer
              ? formatDiscount(bestOffer)
              : summary.best_discount_pct !== null
              ? `${summary.best_discount_pct}% off`
              : 'Offer available';
            const isHighlighted =
              restaurant.best_discount_platform !== null &&
              summary.platform.slug === restaurant.best_discount_platform;
            return (
              <PlatformBadge
                key={summary.platform.id}
                slug={summary.platform.slug}
                discountText={discountText}
                isHighlighted={isHighlighted}
              />
            );
          })}
        </ScrollView>
      )}
    </TouchableOpacity>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    padding: 16,
    marginHorizontal: 16,
    marginVertical: 6,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 3,
  },
  topRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    marginBottom: 6,
  },
  restaurantName: {
    fontSize: 16,
    fontWeight: '700',
    color: '#1A1A2E',
    flex: 1,
    marginRight: 8,
  },
  distanceBadge: {
    backgroundColor: '#E8F5E9',
    borderRadius: 12,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  distanceText: {
    fontSize: 11,
    color: '#1A6B4A',
    fontWeight: '600',
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 8,
    flexWrap: 'wrap',
  },
  locality: {
    fontSize: 12,
    color: '#666666',
    maxWidth: 100,
  },
  separator: {
    fontSize: 12,
    color: '#CCCCCC',
  },
  cuisine: {
    fontSize: 12,
    color: '#666666',
    maxWidth: 100,
  },
  rating: {
    fontSize: 11,
    color: '#F5A623',
  },
  bestDealBanner: {
    backgroundColor: '#FFF8E1',
    borderRadius: 8,
    paddingHorizontal: 10,
    paddingVertical: 6,
    marginBottom: 10,
    borderLeftWidth: 3,
    borderLeftColor: '#F5A623',
  },
  bestDealText: {
    fontSize: 12,
    color: '#E65100',
    fontWeight: '600',
  },
  badgesScroll: {
    marginTop: 4,
  },
  badgesContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingBottom: 2,
  },
});

export default RestaurantCard;
