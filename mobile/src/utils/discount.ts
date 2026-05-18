import { DiningOffer } from '../types';

export const formatDiscount = (offer: DiningOffer): string => {
  if (offer.discount_percentage !== null && offer.discount_percentage > 0) {
    if (offer.max_discount !== null && offer.max_discount > 0) {
      return `${offer.discount_percentage}% off (up to ₹${offer.max_discount})`;
    }
    return `${offer.discount_percentage}% off`;
  }

  if (offer.discount_value !== null && offer.discount_value > 0) {
    if (offer.max_discount !== null && offer.max_discount > 0) {
      return `Up to ₹${offer.max_discount} off`;
    }
    return `Flat ₹${offer.discount_value} off`;
  }

  if (offer.max_discount !== null && offer.max_discount > 0) {
    return `Up to ₹${offer.max_discount} off`;
  }

  return offer.offer_title;
};

export const getBestDiscountLabel = (
  pct: number | null,
  platform: string | null,
): string => {
  if (pct === null || pct === 0) {
    return 'No discount available';
  }
  if (platform === null) {
    return `Best: ${pct}% off`;
  }
  const platformName = getPlatformDisplayName(platform);
  return `Best: ${pct}% off on ${platformName}`;
};

export const getPlatformColor = (slug: string): string => {
  switch (slug.toLowerCase()) {
    case 'swiggy':
      return '#FF5722';
    case 'zomato':
      return '#E23744';
    case 'eazydiner':
      return '#00897B';
    default:
      return '#666666';
  }
};

export const getPlatformDisplayName = (slug: string): string => {
  switch (slug.toLowerCase()) {
    case 'swiggy':
      return 'Swiggy Dineout';
    case 'zomato':
      return 'Zomato Dining';
    case 'eazydiner':
      return 'EazyDiner';
    default:
      return slug.charAt(0).toUpperCase() + slug.slice(1);
  }
};
