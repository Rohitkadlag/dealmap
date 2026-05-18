import React from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Linking,
} from 'react-native';
import { PlatformOfferSummary, DiningOffer } from '../types';
import {
  getPlatformColor,
  getPlatformDisplayName,
  formatDiscount,
} from '../utils/discount';

interface OfferComparisonCardProps {
  platformSummary: PlatformOfferSummary;
}

const OfferRow: React.FC<{
  offer: DiningOffer;
  platformColor: string;
}> = ({ offer, platformColor }) => {
  return (
    <View
      style={[
        styles.offerRow,
        offer.is_best_deal && {
          backgroundColor: platformColor + '10',
          borderColor: platformColor + '40',
          borderWidth: 1,
        },
      ]}>
      <View style={styles.offerHeader}>
        <Text style={styles.offerTitle} numberOfLines={2}>
          {offer.offer_title}
        </Text>
        {offer.is_best_deal && (
          <View style={[styles.bestBadge, { backgroundColor: platformColor }]}>
            <Text style={styles.bestBadgeText}>BEST</Text>
          </View>
        )}
      </View>

      <Text style={[styles.discountAmount, { color: platformColor }]}>
        {formatDiscount(offer)}
      </Text>

      {offer.min_order_value !== null && offer.min_order_value > 0 && (
        <Text style={styles.offerMeta}>
          Min. order: ₹{offer.min_order_value}
        </Text>
      )}

      {offer.valid_times !== null && (
        <Text style={styles.offerMeta}>⏰ {offer.valid_times}</Text>
      )}

      {offer.valid_days !== null && (
        <Text style={styles.offerMeta}>📅 {offer.valid_days}</Text>
      )}

      {offer.terms !== null && (
        <Text style={styles.offerTerms} numberOfLines={2}>
          T&C: {offer.terms}
        </Text>
      )}
    </View>
  );
};

const OfferComparisonCard: React.FC<OfferComparisonCardProps> = ({
  platformSummary,
}) => {
  const { platform, offers, rating, source_url, best_discount_pct } =
    platformSummary;
  const platformColor = getPlatformColor(platform.slug);
  const displayName = getPlatformDisplayName(platform.slug);

  const handleViewOnPlatform = async () => {
    if (source_url) {
      const canOpen = await Linking.canOpenURL(source_url);
      if (canOpen) {
        await Linking.openURL(source_url);
      }
    }
  };

  return (
    <View style={[styles.card, { borderLeftColor: platformColor }]}>
      {/* Platform Header */}
      <View style={styles.platformHeader}>
        <View style={styles.platformInfo}>
          <View
            style={[styles.platformDot, { backgroundColor: platformColor }]}
          />
          <Text style={[styles.platformName, { color: platformColor }]}>
            {displayName}
          </Text>
          {rating !== null && (
            <Text style={styles.platformRating}>⭐ {rating.toFixed(1)}</Text>
          )}
        </View>

        {best_discount_pct !== null && best_discount_pct > 0 && (
          <View
            style={[styles.discountBadge, { backgroundColor: platformColor }]}>
            <Text style={styles.discountBadgeText}>
              Up to {best_discount_pct}% off
            </Text>
          </View>
        )}
      </View>

      {source_url !== null && (
        <TouchableOpacity
          style={[styles.viewButton, { borderColor: platformColor }]}
          onPress={handleViewOnPlatform}
          activeOpacity={0.7}>
          <Text style={[styles.viewButtonText, { color: platformColor }]}>
            View on {displayName} →
          </Text>
        </TouchableOpacity>
      )}

      {/* Offers List */}
      <View style={styles.offersList}>
        {offers.length === 0 ? (
          <Text style={styles.noOffersText}>No specific offers listed</Text>
        ) : (
          offers.map(offer => (
            <OfferRow
              key={offer.id}
              offer={offer}
              platformColor={platformColor}
            />
          ))
        )}
      </View>
    </View>
  );
};

const styles = StyleSheet.create({
  card: {
    backgroundColor: '#FFFFFF',
    borderRadius: 12,
    marginHorizontal: 16,
    marginVertical: 8,
    shadowColor: '#000000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.08,
    shadowRadius: 8,
    elevation: 3,
    borderLeftWidth: 4,
    overflow: 'hidden',
  },
  platformHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingTop: 14,
    paddingBottom: 10,
    backgroundColor: '#FAFAFA',
  },
  platformInfo: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  platformDot: {
    width: 10,
    height: 10,
    borderRadius: 5,
    marginRight: 8,
  },
  platformName: {
    fontSize: 16,
    fontWeight: '700',
    marginRight: 8,
  },
  platformRating: {
    fontSize: 12,
    color: '#666666',
  },
  discountBadge: {
    borderRadius: 12,
    paddingHorizontal: 10,
    paddingVertical: 4,
  },
  discountBadgeText: {
    color: '#FFFFFF',
    fontSize: 11,
    fontWeight: '700',
  },
  viewButton: {
    marginHorizontal: 16,
    marginBottom: 12,
    borderWidth: 1,
    borderRadius: 8,
    paddingVertical: 8,
    alignItems: 'center',
  },
  viewButtonText: {
    fontSize: 13,
    fontWeight: '600',
  },
  offersList: {
    paddingHorizontal: 16,
    paddingBottom: 16,
  },
  offerRow: {
    padding: 12,
    borderRadius: 8,
    marginBottom: 8,
    backgroundColor: '#F9F9F9',
  },
  offerHeader: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    justifyContent: 'space-between',
    marginBottom: 4,
  },
  offerTitle: {
    fontSize: 13,
    fontWeight: '600',
    color: '#1A1A2E',
    flex: 1,
    marginRight: 8,
  },
  bestBadge: {
    borderRadius: 4,
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  bestBadgeText: {
    color: '#FFFFFF',
    fontSize: 9,
    fontWeight: '800',
    letterSpacing: 0.5,
  },
  discountAmount: {
    fontSize: 14,
    fontWeight: '700',
    marginBottom: 4,
  },
  offerMeta: {
    fontSize: 11,
    color: '#888888',
    marginTop: 2,
  },
  offerTerms: {
    fontSize: 10,
    color: '#AAAAAA',
    marginTop: 4,
    fontStyle: 'italic',
  },
  noOffersText: {
    fontSize: 13,
    color: '#999999',
    textAlign: 'center',
    paddingVertical: 16,
    fontStyle: 'italic',
  },
});

export default OfferComparisonCard;
