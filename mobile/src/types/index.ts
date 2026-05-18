export interface Platform {
  id: number;
  name: string;
  slug: string;
  base_url: string;
  color: string;
  logo_url: string | null;
}

export interface DiningOffer {
  id: string;
  offer_title: string;
  discount_percentage: number | null;
  discount_value: number | null;
  max_discount: number | null;
  min_order_value: number | null;
  terms: string | null;
  valid_days: string | null;
  valid_times: string | null;
  is_best_deal: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

// Matches backend PlatformOfferSummary — nested platform object
export interface PlatformOfferSummary {
  platform: Platform;
  best_discount_pct: number | null;
  best_discount_value: number | null;
  offer_count: number;
  offers: DiningOffer[];
  source_url: string | null;
  rating: number | null;
}

export interface RestaurantNearbyItem {
  id: string;
  name: string;
  locality: string;
  city: string;
  address: string;
  latitude: number | null;
  longitude: number | null;
  distance_km: number | null;
  cuisine: string | null;
  avg_rating: number | null;
  primary_image_url: string | null;
  best_discount_pct: number | null;
  best_discount_value: number | null;
  best_discount_platform: string | null;
  platform_count: number;
  platform_summaries: PlatformOfferSummary[];
}

export interface RestaurantDetail extends RestaurantNearbyItem {
  created_at: string;
  updated_at: string;
}

export interface NearbyRestaurantsResponse {
  restaurants: RestaurantNearbyItem[];
  total: number;
  page: number;
  limit: number;
  radius_km: number;
  lat: number;
  lng: number;
}

export interface AreaFilter {
  locality: string;
  count: number;
}

export interface UserLocation {
  latitude: number;
  longitude: number;
}

export type AppScreen = 'permission' | 'nearby' | 'detail' | 'loading';
